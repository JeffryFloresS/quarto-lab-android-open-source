// Lectura/escritura de Quarto .qmd: front matter YAML + Markdown + chunks ```{python} / ```{r}
import { makeCell } from './model.js';

const FENCE_OPEN = /^(`{3,})\s*\{\s*([A-Za-z]+)([^}]*)\}\s*$/;

export function parseQmd(text) {
  text = text.replace(/\r\n/g, '\n');
  let frontMatter = '';
  let body = text;
  const fm = text.match(/^---\n([\s\S]*?)\n---\n?/);
  if (fm) { frontMatter = fm[1]; body = text.slice(fm[0].length); }
  const lines = body.split('\n');
  const cells = [];
  let md = [];
  const flushMd = () => {
    const s = md.join('\n').replace(/^\n+|\n+$/g, '');
    if (s.length) cells.push(makeCell('markdown', null, s));
    md = [];
  };
  let mdFence = null; // bloque ``` / ~~~ literal dentro de Markdown: su contenido no se interpreta
  for (let i = 0; i < lines.length; i++) {
    if (mdFence) {
      md.push(lines[i]);
      const c = lines[i].match(/^\s{0,3}(`{3,}|~{3,})\s*$/);
      if (c && c[1][0] === mdFence[0] && c[1].length >= mdFence.length) mdFence = null;
      continue;
    }
    const plain = lines[i].match(/^\s{0,3}(`{3,}|~{3,})(?!\s*\{)/);
    if (plain && !lines[i].match(FENCE_OPEN)) { mdFence = plain[1]; md.push(lines[i]); continue; }
    const m = lines[i].match(FENCE_OPEN);
    if (m) {
      const fence = m[1];
      const lang = m[2].toLowerCase();
      const code = [];
      i++;
      const closes = (l) => { const t = l.trim(); return t.length >= fence.length && /^`+$/.test(t); };
      while (i < lines.length && !closes(lines[i])) { code.push(lines[i]); i++; }
      flushMd();
      if (lang === 'python' || lang === 'r') {
        const c = makeCell('code', lang, code.join('\n'));
        if (m[3].trim()) c.options = m[3].trim();
        cells.push(c);
      } else {
        // motor no soportado: se conserva como Markdown literal
        cells.push(makeCell('markdown', null, [lines[i - code.length - 1], ...code, fence].join('\n')));
      }
    } else {
      md.push(lines[i]);
    }
  }
  flushMd();
  let title = 'Sin título';
  const t = frontMatter.match(/^title:\s*["']?(.*?)["']?\s*$/m);
  if (t) title = t[1];
  return { meta: { title }, frontMatter, cells };
}

export function serializeQmd(nb) {
  const parts = [];
  if (nb.frontMatter && nb.frontMatter.trim()) parts.push(`---\n${nb.frontMatter.trim()}\n---`);
  for (const c of nb.cells) {
    if (c.kind === 'markdown') parts.push(c.source.replace(/\n+$/, ''));
    else {
      const opt = c.options ? ' ' + c.options : '';
      parts.push('```{' + c.engine + opt + '}\n' + c.source.replace(/\n+$/, '') + '\n```');
    }
  }
  return parts.join('\n\n') + '\n';
}
