// Markdown enriquecido + LaTeX 100% offline, compatible con la sintaxis de Quarto:
// - $...$, $$...$$, \[...\], \begin{align}...\end{align} (KaTeX)
// - Ecuaciones numeradas: $$ ... $$ {#eq-nombre}  y referencias @eq-nombre
// - Bloques ::: {.callout-note}, ::: {#thm-nombre}, ::: {.proof}, ::: {style="text-align:center"}
// - Spans [texto]{.underline} / [texto]{style="color:red"}, ==resaltado==, H~2~O, x^2^, notas al pie, listas de tareas
import MarkdownIt from 'markdown-it';
import texmath from 'markdown-it-texmath';
import footnote from 'markdown-it-footnote';
import sub from 'markdown-it-sub';
import sup from 'markdown-it-sup';
import mark from 'markdown-it-mark';
import deflist from 'markdown-it-deflist';
import tasks from 'markdown-it-task-lists';
import attrs from 'markdown-it-attrs';
import spans from 'markdown-it-bracketed-spans';
import katex from 'katex';
import 'katex/dist/katex.min.css';

// Macros de matemática avanzada disponibles en todas las celdas (y en el HTML exportado).
export const MACROS = {
  '\\R': '\\mathbb{R}', '\\N': '\\mathbb{N}', '\\Z': '\\mathbb{Z}', '\\Q': '\\mathbb{Q}', '\\C': '\\mathbb{C}',
  '\\K': '\\mathbb{K}', '\\F': '\\mathbb{F}',
  '\\E': '\\operatorname{E}', '\\Var': '\\operatorname{Var}', '\\Cov': '\\operatorname{Cov}', '\\Corr': '\\operatorname{Corr}',
  '\\Prob': '\\operatorname{P}', '\\iid': '\\overset{\\text{iid}}{\\sim}', '\\indep': '\\perp\\!\\!\\!\\perp',
  '\\abs': '\\left\\lvert #1 \\right\\rvert', '\\norm': '\\left\\lVert #1 \\right\\rVert',
  '\\inner': '\\left\\langle #1, #2 \\right\\rangle', '\\set': '\\left\\{ #1 \\right\\}',
  '\\floor': '\\left\\lfloor #1 \\right\\rfloor', '\\ceil': '\\left\\lceil #1 \\right\\rceil',
  '\\dd': '\\mathop{}\\!\\mathrm{d}', '\\pd': '\\frac{\\partial #1}{\\partial #2}', '\\od': '\\frac{\\mathrm{d} #1}{\\mathrm{d} #2}',
  '\\tr': '\\operatorname{tr}', '\\rank': '\\operatorname{rank}', '\\diag': '\\operatorname{diag}', '\\sgn': '\\operatorname{sgn}',
  '\\Span': '\\operatorname{span}', '\\Ker': '\\operatorname{Ker}', '\\Img': '\\operatorname{Im}', '\\dom': '\\operatorname{dom}',
  '\\argmin': '\\operatorname*{arg\\,min}', '\\argmax': '\\operatorname*{arg\\,max}',
  '\\T': '^{\\mathsf{T}}', '\\inv': '^{-1}', '\\grad': '\\nabla', '\\divg': '\\nabla\\cdot', '\\rot': '\\nabla\\times',
  '\\Normal': '\\mathcal{N}', '\\Bin': '\\operatorname{Bin}', '\\Pois': '\\operatorname{Pois}', '\\Unif': '\\operatorname{U}',
};

const TITLES = {
  thm: 'Teorema', lem: 'Lema', cor: 'Corolario', prp: 'Proposición', def: 'Definición', exm: 'Ejemplo',
  exr: 'Ejercicio', cnj: 'Conjetura', rem: 'Observación', alg: 'Algoritmo',
};
const CALLOUTS = { note: 'Nota', tip: 'Sugerencia', warning: 'Advertencia', important: 'Importante', caution: 'Precaución' };

// --- Bloques ::: (fenced divs de Pandoc/Quarto) ---
function fencedDivs(md) {
  md.block.ruler.before('fence', 'fenced_div', (state, startLine, endLine, silent) => {
    const start = state.bMarks[startLine] + state.tShift[startLine];
    const max = state.eMarks[startLine];
    const line = state.src.slice(start, max);
    const m = line.match(/^(:{3,})\s*(?:\{([^}]*)\}|([\w-]+))?\s*$/);
    if (!m || (!m[2] && !m[3])) return false;
    if (silent) return true;
    const fence = m[1];
    let next = startLine + 1, depth = 1;
    for (; next < endLine; next++) {
      const s = state.src.slice(state.bMarks[next] + state.tShift[next], state.eMarks[next]).trim();
      if (/^:{3,}\s*(\{[^}]*\}|[\w-]+)\s*$/.test(s)) depth++;
      else if (/^:{3,}$/.test(s) && s.length >= 3) { depth--; if (depth === 0) break; }
    }
    const attr = m[2] || '.' + m[3];
    const open = state.push('fdiv_open', 'div', 1);
    open.meta = parseAttrs(attr);
    open.map = [startLine, next];
    const oldParent = state.parentType, oldLineMax = state.lineMax;
    state.parentType = 'fdiv'; state.lineMax = next;
    state.md.block.tokenize(state, startLine + 1, next);
    state.parentType = oldParent; state.lineMax = oldLineMax;
    state.push('fdiv_close', 'div', -1);
    state.line = next + 1;
    void fence;
    return true;
  }, { alt: ['paragraph', 'reference', 'blockquote', 'list'] });

  // Un encabezado "## Nombre" justo después de ":::" es el título del teorema/cuadro (como en Quarto),
  // y el rótulo "Teorema 1 (Nombre)." se coloca al inicio del primer párrafo.
  md.core.ruler.push('fdiv_titles', (state) => {
    const t = state.tokens;
    for (let i = 0; i < t.length; i++) {
      // Título de tabla estilo Pandoc: párrafo ": Título" justo después de la tabla
      if (t[i].type === 'table_close' && t[i + 1]?.type === 'paragraph_open' && t[i + 2]?.type === 'inline' && /^:\s/.test(t[i + 2].content)) {
        t[i + 1].attrJoin('class', 'table-caption');
        const first = t[i + 2].children[0];
        if (first?.type === 'text') first.content = first.content.replace(/^:\s+/, '');
        continue;
      }
      if (t[i].type !== 'fdiv_open') continue;
      if (t[i].meta.classes.some((c) => c === 'proof' || c === 'demostracion') && t[i + 1]?.type === 'paragraph_open') {
        t[i + 1].meta = { ...(t[i + 1].meta || {}), proofLead: true };
        t[i].meta.leadInParagraph = true;
        continue;
      }
      const a = t[i].meta;
      const special = a.classes.some((c) => c.startsWith('callout-')) || (a.id && TITLES[a.id.split('-')[0]]);
      if (!special) continue;
      if (t[i + 1]?.type === 'heading_open' && t[i + 2]?.type === 'inline') {
        a.titleTokens = t[i + 2].children;
        t.splice(i + 1, 3);
      }
      if (!a.classes.some((c) => c.startsWith('callout-')) && t[i + 1]?.type === 'paragraph_open') {
        t[i + 1].meta = { ...(t[i + 1].meta || {}), lead: a };
        a.leadInParagraph = true;
      }
    }
  });
  const titleHtml = (a, options, env, self) => (a.titleTokens ? self.renderInline(a.titleTokens, options, env) : '');
  const thmLabel = (a, options, env, self) => {
    const pref = a.id.split('-')[0];
    const n = env.__refs?.[a.id]?.n || '';
    const t = titleHtml(a, options, env, self) || (a.name ? md.utils.escapeHtml(a.name) : '');
    return `<span class="thm-title">${TITLES[pref]} ${n}${t ? ` (${t})` : ''}.</span> `;
  };
  const baseP = md.renderer.rules.paragraph_open || ((tk, i, o, e, self) => self.renderToken(tk, i, o));
  md.renderer.rules.paragraph_open = (tokens, idx, options, env, self) => {
    const lead = tokens[idx].meta?.lead;
    const html = baseP(tokens, idx, options, env, self);
    if (tokens[idx].meta?.proofLead) return html + '<span class="proof-title">Demostración.</span> ';
    return lead ? html + thmLabel(lead, options, env, self) : html;
  };

  md.renderer.rules.fdiv_open = (tokens, idx, options, env, self) => {
    const a = tokens[idx].meta;
    const cls = a.classes;
    const style = a.style ? ` style="${a.style}"` : '';
    const callout = cls.find((c) => c.startsWith('callout-'));
    if (callout) {
      const kind = callout.slice(8);
      const title = titleHtml(a, options, env, self) || md.utils.escapeHtml(a.title || CALLOUTS[kind] || 'Nota');
      return `<div class="callout callout-${kind}"${style}><div class="callout-title">${title}</div><div class="callout-body">`;
    }
    const pref = a.id && a.id.split('-')[0];
    if (pref && TITLES[pref]) {
      return `<div class="theorem ${pref}" id="${a.id}"${style}>` + (a.leadInParagraph ? '' : `<p>${thmLabel(a, options, env, self)}</p>`);
    }
    if (cls.includes('proof') || cls.includes('demostracion')) return `<div class="proof"${style}>` + (a.leadInParagraph ? '' : '<span class="proof-title">Demostración.</span> ');
    const id = a.id ? ` id="${a.id}"` : '';
    return `<div class="${cls.join(' ')}"${id}${style}>`;
  };
  md.renderer.rules.fdiv_close = (tokens, idx) => {
    // busca la apertura correspondiente para cerrar correctamente
    let depth = 0;
    for (let i = idx; i >= 0; i--) {
      if (tokens[i].type === 'fdiv_close') depth++;
      if (tokens[i].type === 'fdiv_open' && --depth === 0) {
        const a = tokens[i].meta;
        if (a.classes.some((c) => c.startsWith('callout-'))) return '</div></div>\n';
        if (a.classes.includes('proof') || a.classes.includes('demostracion')) return '<span class="qed">∎</span></div>\n';
        break;
      }
    }
    return '</div>\n';
  };
}

function parseAttrs(s) {
  const out = { classes: [], id: null };
  const re = /([.#][\w-]+)|([\w-]+)="([^"]*)"|([\w-]+)=(\S+)/g;
  let m;
  while ((m = re.exec(s))) {
    if (m[1]?.startsWith('.')) out.classes.push(m[1].slice(1));
    else if (m[1]?.startsWith('#')) out.id = m[1].slice(1);
    else if (m[2]) out[m[2]] = m[3];
    else if (m[4]) out[m[4]] = m[5];
  }
  return out;
}

// $…$ que ocupa varias líneas (Colab/Jupyter lo aceptan, p. ej. matrices con \\begin{pmatrix})
function multilineDollar(md) {
  md.inline.ruler.before('escape', 'math_inline_ml', (state, silent) => {
    const src = state.src, pos = state.pos;
    if (src[pos] !== '$' || src[pos + 1] === '$' || (pos > 0 && src[pos - 1] === '\\')) return false;
    let end = pos + 1;
    while ((end = src.indexOf('$', end)) !== -1 && src[end - 1] === '\\') end++;
    if (end === -1) return false;
    const content = src.slice(pos + 1, end);
    if (!content.includes('\n') || /^\s|\s$/.test(content) || src[end + 1] === '$') return false;
    if (!silent) { const t = state.push('math_inline', 'math', 0); t.markup = '$'; t.content = content; }
    state.pos = end + 1;
    return true;
  });
}

const md = new MarkdownIt({ html: true, linkify: true, typographer: true, breaks: false })
  .use(texmath, { engine: katex, delimiters: ['dollars', 'brackets', 'beg_end'], katexOptions: { throwOnError: false, strict: false, macros: MACROS, trust: true } })
  .use(multilineDollar)
  .use(fencedDivs)
  .use(footnote).use(sub).use(sup).use(mark).use(deflist).use(tasks, { enabled: true })
  .use(spans).use(attrs, { leftDelimiter: '{', rightDelimiter: '}', allowedAttributes: ['id', 'class', 'style', 'width', 'height'] });

const EQ_RE = /\$\$([\s\S]+?)\$\$\s*\{#(eq-[\w-]+)\}/g;
const THM_RE = /^:{3,}\s*\{[^}]*#((thm|lem|cor|prp|def|exm|exr|cnj|rem|alg)-[\w-]+)[^}]*\}/gm;

/** Numeración global del cuaderno (como Quarto): ecuaciones {#eq-x} y teoremas {#thm-x}. */
export function collectRefs(sources) {
  const refs = {}; let eq = 0; const counters = {};
  for (const src of sources) {
    for (const m of src.matchAll(EQ_RE)) refs[m[2]] = { n: ++eq, label: 'Ecuación' };
    for (const m of src.matchAll(THM_RE)) {
      counters[m[2]] = (counters[m[2]] || 0) + 1;
      refs[m[1]] = { n: counters[m[2]], label: TITLES[m[2]] };
    }
  }
  return refs;
}

function preprocess(src, env) {
  const refs = env.__refs;
  src = src.replace(EQ_RE, (_, body, id) => `<span id="${id}"></span>\n\n$$${body.trim()} \\tag{${refs[id]?.n ?? '?'}}$$`);
  src = src.replace(/(^|[^\w@])@((?:eq|thm|lem|cor|prp|def|exm|exr|cnj|rem|alg)-[\w-]+)/g, (all, pre, id) => {
    const r = refs[id];
    if (!r) return `${pre}<span class="xref-missing">?@${id}</span>`;
    return id.startsWith('eq-') ? `${pre}<a class="xref" href="#${id}">(${r.n})</a>` : `${pre}<a class="xref" href="#${id}">${r.label} ${r.n}</a>`;
  });
  return src;
}

let globalRefs = {};
/** Llamar antes de renderizar el cuaderno completo (o tras editar) para numerar de forma global. */
export function setRefs(refs) { globalRefs = refs; }

export function renderMarkdown(src, refs = globalRefs) {
  const env = { __refs: refs };
  return md.render(preprocess(src || '', env), env);
}

export function renderMath(tex, display = false) {
  return katex.renderToString(tex, { throwOnError: false, displayMode: display, macros: MACROS, strict: false });
}

export function escapeHtml(s) {
  return String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
}
