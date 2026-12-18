import './style.css';
import { bridge, isAndroid } from './bridge.js';
import { makeCell, emptyNotebook } from './model.js';
import { parseQmd, serializeQmd } from './qmd.js';
import { parseIpynb, serializeIpynb } from './ipynb.js';
import { renderMarkdown, escapeHtml, collectRefs, setRefs } from './render.js';
import { initRibbon } from './ribbon.js';
import { createEditor } from './editor.js';
import { applyTheme } from './theme.js';
import { startR, runR, resetR } from './rkernel.js';
import defaultThemes from '../../app/src/main/assets/config/themes.json';
import defaultSnippets from '../../app/src/main/assets/config/snippets.json';

const $ = (sel, el = document) => el.querySelector(sel);
const state = { name: 'demo.qmd', nb: null, snippets: [], dirty: false, editors: new Map(), running: false, focused: null };

// Detecta el formato por el contenido: un .qmd que en realidad es JSON de Jupyter/Colab se lee como notebook
function looksLikeIpynb(text) {
  const t = text.replace(/^\uFEFF/, '').trimStart();
  if (!t.startsWith('{')) return false;
  try { const j = JSON.parse(t); return Array.isArray(j.cells); } catch { return false; }
}
function parseAny(text) {
  if (isIpynb() || looksLikeIpynb(text)) return parseIpynb(text.replace(/^\uFEFF/, ''));
  return parseQmd(text);
}
const isIpynb = () => state.name.toLowerCase().endsWith('.ipynb');
const serialize = () => (isIpynb() ? serializeIpynb(state.nb) : serializeQmd(state.nb));

function setStatus(id, text, cls = '') {
  const el = $(`#st-${id}`); el.textContent = text; el.className = 'kstat ' + cls;
}

function markDirty() {
  state.dirty = true; $('#save').classList.add('dirty');
  clearTimeout(markDirty.t); markDirty.t = setTimeout(save, 4000); // autoguardado
}

async function save() {
  clearTimeout(markDirty.t);
  await bridge.saveNotebook(state.name, serialize());
  state.dirty = false; $('#save').classList.remove('dirty');
}

// ---------- Render de salidas ----------
function renderOutputs(cell, el) {
  el.innerHTML = '';
  for (const o of cell.outputs) {
    let node;
    if (o.type === 'image') { node = document.createElement('img'); node.src = 'data:image/png;base64,' + o.png; node.className = 'out-img'; }
    else if (o.type === 'html') { node = document.createElement('div'); node.className = 'out-html'; node.innerHTML = o.html; }
    else { node = document.createElement('pre'); node.className = 'out-' + (o.type === 'error' ? 'error' : o.name === 'stderr' ? 'stderr' : 'text'); node.textContent = o.text; }
    el.appendChild(node);
  }
  el.hidden = cell.outputs.length === 0;
}

// ---------- Celdas ----------
function cellEl(cell) {
  const wrap = document.createElement('section');
  wrap.className = `cell ${cell.kind} ${cell.engine || ''}`;
  wrap.dataset.id = cell.id;
  const label = cell.kind === 'markdown' ? 'MD' : cell.engine === 'r' ? 'R' : 'Py';
  wrap.innerHTML = `
    <div class="cell-bar">
      <button class="tag" data-act="cycle" title="Cambiar tipo">${label}</button>
      <span class="count"></span>
      <span class="spacer"></span>
      <button data-act="snip" title="Insertar snippet">{ }</button>
      <button data-act="up" title="Subir">↑</button>
      <button data-act="down" title="Bajar">↓</button>
      <button data-act="del" title="Eliminar">✕</button>
      <button data-act="run" class="run" title="Ejecutar (Shift+Enter)">▶</button>
    </div>
    <div class="editor"></div>
    <div class="md-view"></div>
    <div class="outputs" hidden></div>`;
  const edHost = $('.editor', wrap);
  const ed = createEditor(edHost, {
    doc: cell.source, engine: cell.kind === 'code' ? cell.engine : null, snippets: state.snippets,
    onChange: (txt) => { cell.source = txt; markDirty(); if (cell.kind === 'markdown') livePreview(cell); },
    onRun: () => runCell(cell),
  });
  state.editors.set(cell.id, ed);
  edHost.addEventListener('focusin', () => {
    state.focused = cell.id;
    document.body.classList.toggle('md-editing', cell.kind === 'markdown');
  });
  if (cell.kind === 'markdown') {
    const view = $('.md-view', wrap);
    view.innerHTML = renderMarkdown(cell.source);
    wrap.classList.toggle('editing', !cell.source.trim());
    view.addEventListener('dblclick', () => startMdEdit(cell));
    view.addEventListener('click', (e) => { if (e.detail === 1 && !cell.source.trim()) startMdEdit(cell); });
  } else {
    renderOutputs(cell, $('.outputs', wrap));
  }
  wrap.querySelector('.cell-bar').addEventListener('click', (e) => {
    const act = e.target.closest('button')?.dataset.act;
    if (act) cellAction(cell, act);
  });
  return wrap;
}

// Vista previa en vivo mientras se escribe (con numeración global de ecuaciones/teoremas)
function refreshRefs() { setRefs(collectRefs(state.nb.cells.filter((c) => c.kind === 'markdown').map((c) => c.source))); }
function livePreview(cell) {
  clearTimeout(livePreview.t);
  livePreview.t = setTimeout(() => {
    refreshRefs();
    const el = $(`[data-id="${cell.id}"] .md-view`);
    if (el) el.innerHTML = renderMarkdown(cell.source);
  }, 250);
}
function startMdEdit(cell) {
  const el = $(`[data-id="${cell.id}"]`);
  el.classList.add('editing');
  state.focused = cell.id;
  document.body.classList.add('md-editing');
  state.editors.get(cell.id).focus();
}
function finishMdEdit() {
  document.body.classList.remove('md-editing');
  const cell = state.nb.cells.find((c) => c.id === state.focused);
  if (cell && cell.kind === 'markdown') {
    const el = $(`[data-id="${cell.id}"]`);
    refreshRefs();
    $('.md-view', el).innerHTML = renderMarkdown(cell.source);
    el.classList.toggle('editing', !cell.source.trim());
    state.editors.get(cell.id)?.view.contentDOM.blur();
  }
}

function renderAll() {
  refreshRefs();
  for (const ed of state.editors.values()) ed.destroy();
  state.editors.clear();
  const list = $('#cells');
  list.innerHTML = '';
  state.nb.cells.forEach((c) => list.appendChild(cellEl(c)));
  $('#title').textContent = state.name;
}

function replaceCellEl(cell) {
  const old = $(`[data-id="${cell.id}"]`);
  state.editors.get(cell.id)?.destroy();
  old.replaceWith(cellEl(cell));
}

function cellAction(cell, act) {
  const cells = state.nb.cells, i = cells.indexOf(cell);
  if (act === 'run') return runCell(cell);
  if (act === 'snip') return openSnippets(cell);
  if (act === 'del') { if (!confirm('¿Eliminar esta celda?')) return; cells.splice(i, 1); }
  if (act === 'up' && i > 0) [cells[i - 1], cells[i]] = [cells[i], cells[i - 1]];
  if (act === 'down' && i < cells.length - 1) [cells[i + 1], cells[i]] = [cells[i], cells[i + 1]];
  if (act === 'cycle') {
    // MD -> Python -> R -> MD
    if (cell.kind === 'markdown') { cell.kind = 'code'; cell.engine = 'python'; }
    else if (cell.engine === 'python') cell.engine = 'r';
    else { cell.kind = 'markdown'; cell.engine = null; cell.outputs = []; }
    replaceCellEl(cell); markDirty(); return;
  }
  markDirty(); renderAll();
}

function addCell(kind, engine) {
  const c = makeCell(kind, engine, '');
  const idx = state.focused ? state.nb.cells.findIndex((x) => x.id === state.focused) + 1 : state.nb.cells.length;
  state.nb.cells.splice(idx || state.nb.cells.length, 0, c);
  renderAll(); markDirty();
  const el = $(`[data-id="${c.id}"]`);
  el.scrollIntoView({ behavior: 'smooth', block: 'center' });
  if (kind === 'markdown') startMdEdit(c); else state.editors.get(c.id).focus();
}

// ---------- Ejecución ----------
let execCount = 0;
async function runCell(cell) {
  const el = $(`[data-id="${cell.id}"]`);
  if (cell.kind === 'markdown') {
    refreshRefs();
    $('.md-view', el).innerHTML = renderMarkdown(cell.source);
    el.classList.toggle('editing', !cell.source.trim());
    if (state.focused === cell.id) document.body.classList.remove('md-editing');
    return;
  }
  el.classList.add('busy');
  $('.count', el).textContent = '[*]';
  const t0 = performance.now();
  try {
    if (cell.engine === 'python') {
      setStatus('py', 'Py: ejecutando', 'busy');
      const res = await bridge.runPython(cell.source);
      cell.outputs = res.outputs || [];
      setStatus('py', 'Py: listo', 'ok');
    } else {
      setStatus('r', 'R: ejecutando', 'busy');
      cell.outputs = await runR(cell.source, bridge, { width: 560, height: 400 });
      setStatus('r', 'R: listo', 'ok');
    }
  } catch (e) {
    cell.outputs = [{ type: 'error', text: String(e.message || e) }];
  }
  el.classList.remove('busy');
  $('.count', el).textContent = `[${++execCount}] ${((performance.now() - t0) / 1000).toFixed(2)} s`;
  renderOutputs(cell, $('.outputs', el));
  markDirty();
}

async function runAll() {
  if (state.running) return;
  state.running = true; $('#runall').disabled = true;
  try { for (const c of state.nb.cells) await runCell(c); }
  finally { state.running = false; $('#runall').disabled = false; }
}

// ---------- Snippets (lista local, filtrada por motor; sin IA) ----------
function openSnippets(cell) {
  const engine = cell.kind === 'markdown' ? 'markdown' : cell.engine;
  const dlg = $('#snipdlg');
  const render = (q = '') => {
    const items = state.snippets.filter((s) => (s.engine === engine || s.engine === 'any') &&
      (s.title + s.category + (s.trigger || '')).toLowerCase().includes(q.toLowerCase()));
    $('#sniplist').innerHTML = items.length ? items.map((s) =>
      `<li data-id="${s.id}"><b>${escapeHtml(s.title)}</b><small>${escapeHtml(s.category)} · ${escapeHtml(s.trigger || '')}</small></li>`).join('')
      : '<li class="empty">No hay snippets para este tipo de celda.</li>';
  };
  render();
  $('#snipq').value = ''; $('#snipq').oninput = (e) => render(e.target.value);
  $('#sniplist').onclick = (e) => {
    const id = e.target.closest('li')?.dataset.id; if (!id) return;
    const s = state.snippets.find((x) => x.id === id);
    dlg.close();
    const el = $(`[data-id="${cell.id}"]`);
    if (cell.kind === 'markdown') el.classList.add('editing');
    state.editors.get(cell.id).insertSnippet(s.body);
  };
  dlg.showModal();
}

// ---------- Exportar ----------
function exportHtml() {
  refreshRefs();
  const css = [...document.querySelectorAll('style')].map((s) => s.textContent).join('\n');
  const body = state.nb.cells.map((c) => {
    if (c.kind === 'markdown') return `<div class="md-view">${renderMarkdown(c.source)}</div>`;
    const outs = c.outputs.map((o) => o.type === 'image' ? `<img class="out-img" src="data:image/png;base64,${o.png}">`
      : o.type === 'html' ? `<div class="out-html">${o.html}</div>` : `<pre class="out-${o.type === 'error' ? 'error' : 'text'}">${escapeHtml(o.text)}</pre>`).join('');
    return `<section class="cell code ${c.engine}"><pre class="src">${escapeHtml(c.source)}</pre><div class="outputs">${outs}</div></section>`;
  }).join('\n');
  return `<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>${escapeHtml(state.nb.meta.title)}</title><style>${css}
:root{${document.documentElement.style.cssText}} body{padding:16px;max-width:900px;margin:auto}</style></head><body class="export">${body}</body></html>`;
}

async function doExport(kind) {
  $('#menu').hidden = true;
  const base = state.name.replace(/\.(qmd|ipynb)$/i, '');
  if (kind === 'qmd') return bridge.exportFile(base + '.qmd', serializeQmd(state.nb), 'text/plain');
  if (kind === 'ipynb') return bridge.exportFile(base + '.ipynb', serializeIpynb(state.nb), 'application/x-ipynb+json');
  if (kind === 'html') return bridge.exportFile(base + '.html', exportHtml(), 'text/html');
}

// ---------- Arranque ----------
async function init() {
  const ctx = await bridge.getContext();
  state.name = ctx.name || 'demo.qmd';
  const themes = ctx.themes || defaultThemes.themes;
  const theme = ctx.theme || themes[0];
  applyTheme(theme, ctx.fontScale || 1);
  state.snippets = (ctx.snippets || defaultSnippets).snippets;
  try {
    state.nb = ctx.text ? parseAny(ctx.text) : emptyNotebook(state.name.replace(/\.\w+$/, ''));
  } catch (e) {
    alert('No se pudo leer el archivo: ' + e.message);
    state.nb = emptyNotebook();
  }
  renderAll();
  initRibbon($('#ribbon'), () => {
    const c = state.nb.cells.find((x) => x.id === state.focused);
    return c && c.kind === 'markdown' ? state.editors.get(c.id)?.view : null;
  });
  $('#ribbon').addEventListener('ribbon-done', finishMdEdit);
  $('#save').onclick = () => save().then(() => bridge.toast('Guardado'));
  $('#runall').onclick = runAll;
  $('#add-md').onclick = () => addCell('markdown');
  $('#add-py').onclick = () => addCell('code', 'python');
  $('#add-r').onclick = () => addCell('code', 'r');
  $('#back').onclick = async () => { if (state.dirty) await save(); bridge.back(); };
  $('#more').onclick = () => { $('#menu').hidden = !$('#menu').hidden; };
  $('#menu').onclick = async (e) => {
    const act = e.target.dataset.act; if (!act) return;
    if (act.startsWith('export-')) return doExport(act.slice(7));
    $('#menu').hidden = true;
    if (act === 'clear') { state.nb.cells.forEach((c) => { c.outputs = []; }); renderAll(); markDirty(); }
    if (act === 'reset') { await bridge.resetPython(); await resetR(); bridge.toast('Variables de Python y R reiniciadas'); }
    if (act === 'fm') {
      const v = prompt('Encabezado YAML (front matter):', state.nb.frontMatter);
      if (v != null) { state.nb.frontMatter = v; markDirty(); }
    }
  };
  setStatus('py', isAndroid ? 'Py: listo' : 'Py: n/d', isAndroid ? 'ok' : '');
  // R arranca en segundo plano si el cuaderno tiene celdas R
  if (state.nb.cells.some((c) => c.engine === 'r')) startR((s) => setStatus('r', s, s.includes('listo') ? 'ok' : 'busy'));
  else setStatus('r', 'R: en espera');
  window.qlabSave = save; // Kotlin lo llama al pausar la app
}

init();
