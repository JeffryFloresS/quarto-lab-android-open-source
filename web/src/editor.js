// Editor de código: CodeMirror 6 con resaltado Python/R/Markdown y snippets locales (sin IA).
import { EditorView, keymap, lineNumbers, highlightActiveLine, drawSelection } from '@codemirror/view';
import { EditorState, Compartment } from '@codemirror/state';
import { defaultKeymap, history, historyKeymap, indentWithTab } from '@codemirror/commands';
import { autocompletion, snippetCompletion, closeBrackets, closeBracketsKeymap, completionKeymap, snippet } from '@codemirror/autocomplete';
import { StreamLanguage, HighlightStyle, syntaxHighlighting, indentOnInput, bracketMatching } from '@codemirror/language';
import { python } from '@codemirror/lang-python';
import { markdown } from '@codemirror/lang-markdown';
import { r as rMode } from '@codemirror/legacy-modes/mode/r';
import { tags as t } from '@lezer/highlight';
import { fieldsExt, nextField } from './fields.js';

const highlight = HighlightStyle.define([
  { tag: [t.keyword, t.controlKeyword, t.definitionKeyword, t.operatorKeyword], color: 'var(--syn-keyword)' },
  { tag: [t.string, t.special(t.string)], color: 'var(--syn-string)' },
  { tag: [t.number, t.bool, t.null], color: 'var(--syn-number)' },
  { tag: [t.comment, t.lineComment, t.blockComment], color: 'var(--syn-comment)', fontStyle: 'italic' },
  { tag: [t.function(t.variableName), t.function(t.propertyName)], color: 'var(--syn-function)' },
  { tag: [t.heading], color: 'var(--primary)', fontWeight: 'bold' },
  { tag: [t.emphasis], fontStyle: 'italic' },
  { tag: [t.strong], fontWeight: 'bold' },
]);

const baseTheme = EditorView.theme({
  '&': { backgroundColor: 'transparent', color: 'var(--on-surface)', fontSize: 'var(--code-size)' },
  '.cm-content': { fontFamily: 'var(--code-font)', caretColor: 'var(--primary)', padding: '6px 0' },
  '.cm-gutters': { backgroundColor: 'transparent', color: 'var(--muted)', border: 'none' },
  '.cm-activeLine': { backgroundColor: 'var(--active-line)' },
  '&.cm-focused': { outline: 'none' },
  '.cm-tooltip': { backgroundColor: 'var(--surface)', color: 'var(--on-surface)', border: '1px solid var(--border)' },
  '.cm-tooltip-autocomplete ul li[aria-selected]': { backgroundColor: 'var(--primary)', color: 'var(--on-primary)' },
});

// Convierte la sintaxis ${1:texto} del JSON a la de CodeMirror (#{1:texto} no hace falta: CM acepta ${})
function snippetSource(snippets, engine) {
  const list = snippets.filter((s) => s.engine === engine || s.engine === 'any');
  const options = list.map((s) => snippetCompletion(s.body, {
    label: s.trigger || s.title, detail: s.title, info: s.category, type: 'text', boost: 10,
  }));
  return (ctx) => {
    const word = ctx.matchBefore(/[!\w.]+/);
    if (!word || (word.from === word.to && !ctx.explicit)) return null;
    return { from: word.from, options, validFor: /^[!\w.]*$/ };
  };
}

export function createEditor(parent, { doc, engine, snippets, onChange, onRun }) {
  const lang = new Compartment();
  const langExt = engine === 'python' ? python() : engine === 'r' ? StreamLanguage.define(rMode) : markdown();
  const view = new EditorView({
    parent,
    state: EditorState.create({
      doc,
      extensions: [
        engine ? lineNumbers() : [],
        history(), drawSelection(), indentOnInput(), bracketMatching(), closeBrackets(), highlightActiveLine(),
        EditorView.lineWrapping,
        fieldsExt,
        lang.of(langExt),
        syntaxHighlighting(highlight),
        baseTheme,
        autocompletion({ override: [snippetSource(snippets || [], engine || 'markdown')], activateOnTyping: true }),
        keymap.of([
          { key: 'Shift-Enter', run: () => { onRun && onRun(); return true; } },
          { key: 'Mod-Enter', run: () => { onRun && onRun(); return true; } },
          { key: 'Alt-n', run: (v) => nextField(v) },
          { key: 'Tab', run: (v) => !engine && nextField(v) },
          ...closeBracketsKeymap, ...defaultKeymap, ...historyKeymap, ...completionKeymap, indentWithTab,
        ]),
        EditorView.updateListener.of((u) => { if (u.docChanged) onChange(u.state.doc.toString()); }),
      ],
    }),
  });
  return {
    view,
    insertSnippet(body) {
      const { from, to } = view.state.selection.main;
      snippet(body)({ state: view.state, dispatch: view.dispatch }, null, from, to);
      view.focus();
    },
    focus: () => view.focus(),
    destroy: () => view.destroy(),
  };
}
