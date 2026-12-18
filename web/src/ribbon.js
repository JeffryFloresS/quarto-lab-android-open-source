// Cinta de opciones (tipo Word) para celdas de texto: formato, tablas, ecuaciones, símbolos y
// matemática avanzada. Los botones no roban el foco del editor (el teclado del teléfono no se cierra).
import { RIBBON } from './ribbon-data.js';
import { renderMath, renderMarkdown, escapeHtml } from './render.js';
import { insertTemplate, wrapSelection, toggleLinePrefix, wrapBlock, nextField } from './fields.js';

let getView = () => null;
let tab = 'inicio';
const $ = (s, el = document) => el.querySelector(s);

function labelHtml(item) {
  // Etiquetas que parecen LaTeX se dibujan con KaTeX
  if (item.sym || (item.m && /\\|\^|_/.test(item.label) && !/[áéíóúñ]/i.test(item.label) && item.label.length < 60)) {
    try { return renderMath(item.label); } catch { /* cae a texto */ }
  }
  return item.label;
}

export function initRibbon(host, viewGetter) {
  getView = viewGetter;
  host.innerHTML = `
    <div class="rb-top"><div class="rb-tabs">${RIBBON.map((t) => `<button data-tab="${t.id}">${t.name}</button>`).join('')}</div>
      <div class="rb-cmds"><button data-cmd="next" title="Siguiente campo (Tab)">⇥</button>
      <button data-cmd="undo" title="Deshacer">↶</button>
      <button data-cmd="done" title="Terminar edición" class="rb-done">✓</button></div>
    </div>
    <div class="rb-body"></div>`;
  const body = $('.rb-body', host);
  const draw = () => {
    host.querySelectorAll('.rb-tabs [data-tab]').forEach((b) => b.classList.toggle('on', b.dataset.tab === tab));
    const t = RIBBON.find((x) => x.id === tab);
    body.innerHTML = t.groups.map((g, gi) => `
      <div class="rb-group"><div class="rb-items ${g.items[0]?.sym ? 'sym' : ''}">${g.items.map((it, ii) =>
        `<button data-g="${gi}" data-i="${ii}" title="${escapeHtml(it.title || it.tex || it.label)}">${labelHtml(it)}</button>`).join('')}</div>
        <div class="rb-gname">${g.name}</div></div>`).join('');
    body.scrollLeft = 0;
  };
  draw();
  // Evita que el editor pierda el foco al tocar la cinta
  host.addEventListener('pointerdown', (e) => { if (e.target.closest('button')) e.preventDefault(); });
  host.addEventListener('click', (e) => {
    const b = e.target.closest('button'); if (!b) return;
    if (b.dataset.tab) { tab = b.dataset.tab; draw(); return; }
    const view = getView();
    if (b.dataset.cmd === 'done') { host.dispatchEvent(new CustomEvent('ribbon-done', { bubbles: true })); return; }
    if (!view) return;
    if (b.dataset.cmd === 'next') return nextField(view);
    if (b.dataset.cmd === 'undo') { import('@codemirror/commands').then((m) => m.undo(view)); return; }
    const t = RIBBON.find((x) => x.id === tab);
    const item = t.groups[+b.dataset.g].items[+b.dataset.i];
    run(item, view);
  });
}

function run(item, view) {
  if (item.wrap) return wrapSelection(view, item.wrap[0].replace(/⟨\d+:([^⟩]*)⟩/g, '$1'), item.wrap[1], item.wrap[2]);
  if (item.line) return toggleLinePrefix(view, item.line);
  if (item.wrapBlock) return wrapBlock(view, item.wrapBlock[0], item.wrapBlock[1]);
  if (item.dialog) return DIALOGS[item.dialog](view);
  if (item.sym) return insertTemplate(view, item.tex + ' ', { math: true });
  if (item.tpl) return insertTemplate(view, item.tpl, { math: !!item.m, block: !!item.b });
}

// ---------------- Diálogos ----------------
function dialog(title, html, onOk, { preview } = {}) {
  const d = document.createElement('dialog');
  d.className = 'rb-dialog';
  d.innerHTML = `<h3>${title}</h3><div class="rb-form">${html}</div>${preview ? '<div class="rb-preview"></div>' : ''}
    <div class="rb-actions"><button value="cancel" class="ghost">Cancelar</button><button value="ok" class="primary">Insertar</button></div>`;
  document.body.appendChild(d);
  const upd = () => { if (preview) { try { $('.rb-preview', d).innerHTML = preview(d); } catch (e) { $('.rb-preview', d).textContent = e.message; } } };
  d.addEventListener('input', upd);
  d.addEventListener('change', upd);
  d.querySelector('.rb-actions').addEventListener('click', (e) => {
    const v = e.target.closest('button')?.value; if (!v) return;
    if (v === 'ok') onOk(d);
    d.close(); d.remove();
  });
  d.addEventListener('cancel', () => d.remove());
  d.showModal();
  upd();
  return d;
}
const val = (d, n) => d.querySelector(`[name=${n}]`).value;
const num = (d, n, lo, hi) => Math.max(lo, Math.min(hi, parseInt(val(d, n), 10) || lo));

function tableMd(d) {
  const r = num(d, 'rows', 1, 30), c = num(d, 'cols', 1, 12), al = val(d, 'align');
  const sep = { izq: ':---', centro: ':---:', der: '---:', auto: '---' }[al];
  const head = '| ' + Array.from({ length: c }, (_, j) => `Col ${j + 1}`).join(' | ') + ' |';
  const line = '|' + Array.from({ length: c }, () => sep).join('|') + '|';
  const rows = Array.from({ length: r }, (_, i) => '| ' + Array.from({ length: c }, (_, j) => (val(d, 'fill') === 'coord' ? `${i + 1},${j + 1}` : ' ')).join(' | ') + ' |');
  let out = [head, line, ...rows].join('\n');
  const cap = val(d, 'caption').trim();
  if (cap) out += `\n\n: ${cap}`;
  return out;
}

function matrixTex(d) {
  const r = num(d, 'rows', 1, 12), c = num(d, 'cols', 1, 12), env = val(d, 'env'), fill = val(d, 'fill'), name = val(d, 'name').trim();
  const L = name ? name.toLowerCase() : 'a';
  const cell = (i, j) => ({
    sym: `${L}_{${i}${j}}`, zero: '0', id: i === j ? '1' : '0', empty: ' ', diag: i === j ? `\\lambda_{${i}}` : '0',
    dots: `${L}_{${i}${j}}`,
  }[fill]);
  let body;
  if (fill === 'dots' && (r > 3 || c > 3)) {
    // forma general m×n con puntos suspensivos
    const R = ['1', '2', '\\vdots', r > 3 ? 'm' : String(r)], C = ['1', '2', '\\cdots', c > 3 ? 'n' : String(c)];
    body = R.slice(0, Math.min(4, r)).map((ri, a) => C.slice(0, Math.min(4, c)).map((cj, b) => {
      if (ri === '\\vdots' && cj === '\\cdots') return '\\ddots';
      if (ri === '\\vdots') return '\\vdots';
      if (cj === '\\cdots') return '\\cdots';
      return `${L}_{${ri}${cj}}`;
    }).join(' & ')).join(' \\\\\n');
  } else {
    body = Array.from({ length: r }, (_, i) => Array.from({ length: c }, (_, j) => cell(i + 1, j + 1)).join(' & ')).join(' \\\\\n');
  }
  let tex;
  if (env === 'aug') tex = `\\left[\\begin{array}{${'c'.repeat(Math.max(1, c - 1))}|c}\n${body}\n\\end{array}\\right]`;
  else tex = `\\begin{${env}}\n${body}\n\\end{${env}}`;
  return (name ? `${name} = ` : '') + tex;
}

function systemTex(d) {
  const n = num(d, 'eqs', 1, 10), m = num(d, 'vars', 1, 10), style = val(d, 'style'), names = val(d, 'names');
  const vars = names === 'xyz' && m <= 4 ? ['x', 'y', 'z', 'w'].slice(0, m) : Array.from({ length: m }, (_, j) => `x_{${j + 1}}`);
  const rows = Array.from({ length: n }, (_, i) => {
    const terms = vars.map((v, j) => `a_{${i + 1}${j + 1}}${v}`);
    return style === 'aligned'
      ? terms.join(' &{}+{}& ') + ` &{}={}& b_{${i + 1}}`
      : terms.join(' + ') + ` = b_{${i + 1}}`;
  });
  if (style === 'cases') return `\\begin{cases}\n${rows.join(' \\\\\n')}\n\\end{cases}`;
  if (style === 'aligned') return `\\left\\{\n\\begin{alignedat}{${m + 1}}\n${rows.join(' \\\\\n')}\n\\end{alignedat}\n\\right.`;
  return `\\begin{array}{${'r'.repeat(m)}l}\n${rows.map((r) => r.replace(/ \+ /g, ' & + ').replace(' = ', ' & = ')).join(' \\\\\n')}\n\\end{array}`;
}

const DIALOGS = {
  table(view) {
    dialog('Insertar tabla', `
      <label>Filas <input name="rows" type="number" value="3" min="1" max="30"></label>
      <label>Columnas <input name="cols" type="number" value="3" min="1" max="12"></label>
      <label>Alineación <select name="align"><option value="auto">Automática</option><option value="izq">Izquierda</option><option value="centro">Centro</option><option value="der">Derecha</option></select></label>
      <label>Relleno <select name="fill"><option value="vacio">Vacío</option><option value="coord">Coordenadas (fila,col)</option></select></label>
      <label class="wide">Título (opcional) <input name="caption" placeholder="Tabla 1: …"></label>`,
    (d) => insertTemplate(view, tableMd(d), { block: true }),
    { preview: (d) => renderMarkdown(tableMd(d)) });
  },
  matrix(view) {
    dialog('Generador de matrices', `
      <label>Filas <input name="rows" type="number" value="3" min="1" max="12"></label>
      <label>Columnas <input name="cols" type="number" value="3" min="1" max="12"></label>
      <label>Delimitador <select name="env">
        <option value="pmatrix">( ) pmatrix</option><option value="bmatrix">[ ] bmatrix</option>
        <option value="vmatrix">| | determinante</option><option value="Vmatrix">‖ ‖ norma</option>
        <option value="Bmatrix">{ } Bmatrix</option><option value="matrix">sin delimitador</option>
        <option value="aug">[A | b] aumentada</option></select></label>
      <label>Contenido <select name="fill">
        <option value="sym">a₁₁, a₁₂, …</option><option value="dots">General m×n (con ⋯ ⋮ ⋱)</option>
        <option value="id">Identidad</option><option value="zero">Ceros</option>
        <option value="diag">Diagonal (λᵢ)</option><option value="empty">Vacía</option></select></label>
      <label class="wide">Nombre (opcional) <input name="name" placeholder="A"></label>`,
    (d) => insertTemplate(view, matrixTex(d), { math: true, block: true }),
    { preview: (d) => renderMath(matrixTex(d), true) });
  },
  system(view) {
    dialog('Sistema de ecuaciones', `
      <label>Ecuaciones <input name="eqs" type="number" value="3" min="1" max="10"></label>
      <label>Incógnitas <input name="vars" type="number" value="3" min="1" max="10"></label>
      <label>Estilo <select name="style"><option value="aligned">Llave + alineado</option><option value="cases">cases</option><option value="array">Columnas (array)</option></select></label>
      <label>Variables <select name="names"><option value="xyz">x, y, z</option><option value="xi">x₁, x₂, …</option></select></label>`,
    (d) => insertTemplate(view, systemTex(d), { math: true, block: true }),
    { preview: (d) => renderMath(systemTex(d), true) });
  },
  async mathlive(view) {
    const ml = await import('mathlive');
    ml.MathfieldElement.fontsDirectory = `${location.origin}/app/mathlive-fonts/`;
    ml.MathfieldElement.soundsDirectory = null;
    const { from, to } = view.state.selection.main;
    const initial = view.state.sliceDoc(from, to).replace(/^\$+|\$+$/g, '');
    const d = dialog('Editor visual de ecuaciones', `
      <math-field class="wide" math-virtual-keyboard-policy="auto"></math-field>
      <label>Modo <select name="mode"><option value="inline">En línea $…$</option><option value="block">Bloque $$…$$</option><option value="num">Bloque numerado</option></select></label>
      <label>Etiqueta (si es numerada) <input name="label" placeholder="eq-nombre"></label>
      <p class="hint wide">Escribe con el teclado matemático: fracciones con «/», potencias con «^», raíces, matrices y más. El resultado se guarda como LaTeX.</p>`,
    (dd) => {
      const tex = dd.querySelector('math-field').value;
      const mode = val(dd, 'mode');
      const lbl = (val(dd, 'label').trim() || 'eq-' + Date.now().toString(36)).replace(/^#?(eq-)?/, 'eq-');
      if (mode === 'inline') insertTemplate(view, `$${tex}$`, {});
      else if (mode === 'block') insertTemplate(view, `$$\n${tex}\n$$`, { block: true });
      else insertTemplate(view, `$$\n${tex}\n$$ {#${lbl}}`, { block: true });
      window.mathVirtualKeyboard?.hide();
    });
    const mf = d.querySelector('math-field');
    mf.value = initial;
    setTimeout(() => mf.focus(), 50);
  },
};
