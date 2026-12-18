// Puente JS <-> Kotlin. En Android existe window.QLabAndroid (@JavascriptInterface).
// En navegador (desarrollo/pruebas) se usa un simulador con localStorage.
const pending = new Map();
let seq = 0;
window.__qlabResolve = (id, payload) => {
  const p = pending.get(id);
  if (!p) return;
  pending.delete(id);
  try { p.resolve(JSON.parse(payload)); } catch (e) { p.reject(e); }
};

const native = window.QLabAndroid;
export const isAndroid = !!native;

function call(method, ...args) {
  if (!native) return mock(method, ...args);
  const id = `r${++seq}`;
  return new Promise((resolve, reject) => {
    pending.set(id, { resolve, reject });
    native.call(id, method, JSON.stringify(args));
  });
}

// --- Simulador para navegador ---
const DEFAULT_THEME = null;
async function mock(method, ...args) {
  const ls = window.localStorage;
  switch (method) {
    case 'getContext': {
      const params = new URLSearchParams(location.search);
      const name = params.get('file') || 'demo.qmd';
      return { name, text: ls.getItem('nb:' + name), theme: DEFAULT_THEME, snippets: null, fontScale: 1 };
    }
    case 'saveNotebook': ls.setItem('nb:' + args[0], args[1]); return { ok: true };
    case 'exportFile': {
      const [name, text, mime] = args;
      const a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob([text], { type: mime }));
      a.download = name; a.click();
      return { ok: true };
    }
    case 'runPython':
      return { outputs: [{ type: 'error', text: 'Python se ejecuta con Chaquopy solo dentro de la app Android.' }] };
    case 'resetPython': return { ok: true };
    case 'listExchange': return JSON.parse(ls.getItem('exchange') || '{}');
    case 'writeExchange': {
      const ex = JSON.parse(ls.getItem('exchange') || '{}');
      ex[args[0]] = args[1]; ls.setItem('exchange', JSON.stringify(ex)); return { ok: true };
    }
    case 'toast': console.log('[toast]', args[0]); return { ok: true };
    case 'back': history.back(); return { ok: true };
    default: throw new Error('Método no simulado: ' + method);
  }
}

export const bridge = {
  getContext: () => call('getContext'),
  saveNotebook: (name, text) => call('saveNotebook', name, text),
  exportFile: (name, text, mime) => call('exportFile', name, text, mime),
  runPython: (code) => call('runPython', code),
  resetPython: () => call('resetPython'),
  // carpeta compartida Python <-> R: { nombreArchivo: base64 }
  listExchange: () => call('listExchange'),
  writeExchange: (name, text) => call('writeExchange', name, text),
  toast: (msg) => call('toast', msg),
  back: () => call('back'),
};
