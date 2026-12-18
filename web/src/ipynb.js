// Lectura/escritura de Jupyter .ipynb (nbformat 4).
// Las celdas R se guardan con la magia %%R (convención rpy2), compatible con Jupyter de escritorio.
import { makeCell } from './model.js';

const joinSrc = (s) => (Array.isArray(s) ? s.join('') : s || '');
const splitSrc = (s) => {
  if (!s) return [];
  const lines = s.split('\n');
  return lines.map((l, i) => (i < lines.length - 1 ? l + '\n' : l)).filter((l) => l !== '');
};

export function parseIpynb(text) {
  const nb = JSON.parse(text);
  const cells = [];
  const kernel = String(nb.metadata?.kernelspec?.language || nb.metadata?.language_info?.name || '').toLowerCase();
  const kernelName = String(nb.metadata?.kernelspec?.name || '').toLowerCase();
  const nativeR = kernel === 'r' || kernelName === 'ir';
  const unsupported = !nativeR && Boolean(kernel && kernel !== 'python' && kernel !== 'python3');
  for (const c of nb.cells || []) {
    const src = joinSrc(c.source);
    if (c.cell_type === 'markdown' || c.cell_type === 'raw') {
      // Imágenes pegadas en Colab/Jupyter (attachment:nombre) → data URI, para verlas sin conexión
      let text = src;
      if (c.attachments) {
        text = text.replace(/\(attachment:([^)\s]+)\)/g, (all, name) => {
          const a = c.attachments[name] || c.attachments[decodeURIComponent(name)];
          const mime = a && Object.keys(a)[0];
          return mime ? `(data:${mime};base64,${joinSrc(a[mime]).replace(/\n/g, '')})` : all;
        });
      }
      cells.push(makeCell('markdown', null, text));
    } else if (c.cell_type === 'code') {
      let engine = nativeR ? 'r' : 'python', code = src;
      if (unsupported && !/^%%R\b/.test(src) && !['r', 'python'].includes(c.metadata?.qlab_engine)) {
        // Preserve unsupported kernel code as text, never silently execute it as Python.
        const longest = Math.max(2, ...Array.from(src.matchAll(/`+/g), (m) => m[0].length));
        const fence = '`'.repeat(longest + 1);
        cells.push(makeCell('markdown', null, fence + '\n' + src + '\n' + fence));
        continue;
      }
      if (/^%%R\b/.test(src)) { engine = 'r'; code = src.replace(/^%%R[^\n]*\n?/, ''); }
      else if (['r', 'python'].includes(c.metadata?.qlab_engine)) engine = c.metadata.qlab_engine;
      const cell = makeCell('code', engine, code);
      cell.outputs = (c.outputs || []).map(fromJupyterOutput).filter(Boolean);
      cells.push(cell);
    }
  }
  const title = (nb.metadata && nb.metadata.title) || 'Sin título';
  return { meta: { title, jupyter: nb.metadata || {} }, frontMatter: `title: "${title}"`, cells };
}

function fromJupyterOutput(o) {
  if (o.output_type === 'stream') return { type: 'stream', name: o.name, text: joinSrc(o.text) };
  if (o.output_type === 'error') return { type: 'error', text: `${o.ename}: ${o.evalue}` };
  const d = o.data || {};
  if (d['image/png']) return { type: 'image', png: joinSrc(d['image/png']).replace(/\n/g, '') };
  if (d['text/html']) return { type: 'html', html: joinSrc(d['text/html']) };
  if (d['text/plain']) return { type: 'text', text: joinSrc(d['text/plain']) };
  return null;
}

function toJupyterOutput(o, n) {
  switch (o.type) {
    case 'stream': return { output_type: 'stream', name: o.name || 'stdout', text: splitSrc(o.text) };
    case 'error': return { output_type: 'error', ename: 'Error', evalue: o.text || '', traceback: [o.text || ''] };
    case 'image': return { output_type: 'display_data', data: { 'image/png': o.png }, metadata: {} };
    case 'html': return { output_type: 'execute_result', execution_count: n, data: { 'text/html': splitSrc(o.html), 'text/plain': ['<HTML>'] }, metadata: {} };
    default: return { output_type: 'execute_result', execution_count: n, data: { 'text/plain': splitSrc(o.text) }, metadata: {} };
  }
}

export function serializeIpynb(nb) {
  let n = 0;
  const codeCells = nb.cells.filter(c => c.kind === 'code');
  const nativeR = codeCells.length > 0 && codeCells.every(c => c.engine === 'r');
  const cells = nb.cells.map((c, index) => {
    if (c.kind === 'markdown') return { id: 'cell-' + (index + 1), cell_type: 'markdown', metadata: {}, source: splitSrc(c.source) };
    n++;
    const src = c.engine === 'r' && !nativeR ? '%%R\n' + c.source : c.source;
    return {
      id: 'cell-' + (index + 1), cell_type: 'code', execution_count: c.outputs.length ? n : null,
      metadata: { qlab_engine: c.engine }, outputs: c.outputs.map((o) => toJupyterOutput(o, n)), source: splitSrc(src),
    };
  });
  const metadata = Object.assign({}, nb.meta.jupyter || {}, {
    kernelspec: nativeR ? { display_name: 'R', language: 'R', name: 'ir' } : { display_name: 'Python 3', language: 'python', name: 'python3' },
    language_info: { name: nativeR ? 'R' : 'python' },
    title: nb.meta.title,
  });
  return JSON.stringify({ cells, metadata, nbformat: 4, nbformat_minor: 5 }, null, 1) + '\n';
}
