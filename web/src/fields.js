// Inserción de plantillas con campos editables (⟨n:texto⟩) sobre CodeMirror, sin depender de la
// sintaxis de snippets (que no admite llaves de LaTeX dentro de los campos).
import { StateField, StateEffect, EditorSelection } from '@codemirror/state';
import { Decoration, EditorView } from '@codemirror/view';

const setFields = StateEffect.define();
const fieldMark = Decoration.mark({ class: 'cm-tplfield' });

export const fieldsExt = StateField.define({
  create: () => Decoration.none,
  update(value, tr) {
    value = value.map(tr.changes);
    for (const e of tr.effects) if (e.is(setFields)) value = e.value;
    return value;
  },
  provide: (f) => EditorView.decorations.from(f),
});

/** Convierte "⟨1:x⟩ + ⟨2:y⟩" en texto plano + lista de rangos de campos. */
export function parseTemplate(tpl) {
  let text = '';
  const fields = [];
  const re = /⟨(\d+):([^⟩]*)⟩/g;
  let last = 0, m;
  while ((m = re.exec(tpl))) {
    text += tpl.slice(last, m.index);
    fields.push({ n: +m[1], from: text.length, to: text.length + m[2].length });
    text += m[2];
    last = m.index + m[0].length;
  }
  text += tpl.slice(last);
  fields.sort((a, b) => a.n - b.n || a.from - b.from);
  return { text, fields };
}

/** ¿El cursor está dentro de una fórmula ($...$, $$...$$ o \[...\])? */
export function isInMath(doc, pos) {
  const s = doc.slice(0, pos);
  let inline = false, display = false;
  for (let i = 0; i < s.length; i++) {
    const c = s[i];
    if (c === '\\') { if (s[i + 1] === '[' && !inline) display = true; else if (s[i + 1] === ']') display = false; i++; continue; }
    if (c === '$') {
      if (s[i + 1] === '$') { if (!inline) display = !display; i++; }
      else if (!display) inline = !inline;
    }
  }
  return inline || display;
}

export function insertTemplate(view, tpl, { math = false, block = false, selectionAsFirst = true } = {}) {
  const st = view.state;
  const { from, to } = st.selection.main;
  const selected = st.sliceDoc(from, to);
  const docText = st.doc.toString();
  if (math && !isInMath(docText, from)) tpl = block ? `$$\n${tpl}\n$$` : `$${tpl}$`;
  let { text, fields } = parseTemplate(tpl);
  // Si había texto seleccionado, reemplaza el primer campo
  if (selected && selectionAsFirst && fields.length) {
    const f0 = fields[0];
    text = text.slice(0, f0.from) + selected + text.slice(f0.to);
    const delta = selected.length - (f0.to - f0.from);
    fields = fields.map((f, i) => (i === 0 ? { ...f, to: f.from + selected.length } : f.from > f0.from ? { ...f, from: f.from + delta, to: f.to + delta } : f));
  }
  let prefix = '', suffix = '';
  if (block) {
    const line = st.doc.lineAt(from);
    if (from > line.from && line.text.trim()) prefix = '\n\n';
    else if (line.number > 1 && st.doc.line(line.number - 1).text.trim() && !line.text.trim()) prefix = '\n';
    const after = st.doc.lineAt(to);
    suffix = to < after.to ? '\n\n' : '\n';
  }
  const base = from + prefix.length;
  const ranges = fields.map((f) => fieldMark.range(base + f.from, base + f.to));
  const first = fields.length ? fields[fields.length > 1 && selected ? 1 : 0] : null;
  const sel = first ? EditorSelection.range(base + first.from, base + first.to) : EditorSelection.cursor(base + text.length);
  view.dispatch({
    changes: { from, to, insert: prefix + text + suffix },
    selection: sel,
    effects: setFields.of(Decoration.set(ranges.filter((r) => r.from < r.to || true), true)),
    scrollIntoView: true,
  });
  view.focus();
}

/** Selecciona el siguiente campo de plantilla después del cursor. */
export function nextField(view) {
  const set = view.state.field(fieldsExt);
  const pos = view.state.selection.main.to;
  let target = null;
  set.between(pos, view.state.doc.length, (f, t) => { if (!target && f >= pos && !(f === view.state.selection.main.from && t === pos)) target = { f, t }; });
  if (!target) set.between(0, pos, (f, t) => { if (!target) target = { f, t }; });
  if (!target) return false;
  view.dispatch({ selection: EditorSelection.range(target.f, target.t), scrollIntoView: true });
  view.focus();
  return true;
}

export function wrapSelection(view, before, after, placeholder = 'texto') {
  const { from, to } = view.state.selection.main;
  const sel = view.state.sliceDoc(from, to) || placeholder;
  const tpl = before + '⟨1:' + sel + '⟩' + after;
  insertTemplate(view, tpl, { selectionAsFirst: false });
}

export function toggleLinePrefix(view, prefix) {
  const st = view.state;
  const { from, to } = st.selection.main;
  const changes = [];
  const l1 = st.doc.lineAt(from).number, l2 = st.doc.lineAt(to).number;
  const strip = /^(#{1,6} |- \[ \] |- |\d+\. |> )/;
  for (let n = l1; n <= l2; n++) {
    const line = st.doc.line(n);
    const m = line.text.match(strip);
    if (m && m[0] === prefix) changes.push({ from: line.from, to: line.from + m[0].length, insert: '' });
    else if (m) changes.push({ from: line.from, to: line.from + m[0].length, insert: prefix });
    else changes.push({ from: line.from, insert: prefix });
  }
  view.dispatch({ changes });
  view.focus();
}

export function wrapBlock(view, open, close) {
  const st = view.state;
  const { from, to } = st.selection.main;
  const a = st.doc.lineAt(from), b = st.doc.lineAt(to);
  const inner = st.sliceDoc(a.from, b.to) || 'Texto';
  insertTemplateRange(view, a.from, b.to, `${open}\n⟨1:${inner}⟩\n${close}`);
}

function insertTemplateRange(view, from, to, tpl) {
  view.dispatch({ selection: EditorSelection.range(from, to) });
  insertTemplate(view, tpl, { selectionAsFirst: false });
}
