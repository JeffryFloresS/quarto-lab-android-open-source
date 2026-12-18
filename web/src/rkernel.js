// Motor R: webR (R compilado a WebAssembly) servido desde los assets de la app, sin red.
import { pullExchange } from './exchange.js';
let webR = null;
let ready = null;
const EX_DIR = '/home/web_user/datos'; // carpeta compartida con Python (misma en ambos motores)
const known = new Map(); // nombre -> contenido ya sincronizado

const R_PRELUDE = `
local({
  repo <- "${location.origin}/webr-repo"
  options(repos = c(QLAB = repo), webr_pkg_repos = repo)
})
setwd("${EX_DIR}")
qlab_share <- function(df, name) {
  utils::write.csv(df, file.path("${EX_DIR}", paste0(name, ".csv")), row.names = FALSE)
  invisible(name)
}
qlab_get <- function(name) utils::read.csv(file.path("${EX_DIR}", paste0(name, ".csv")))
qlab_list <- function() sub("\\\\.csv$", "", list.files("${EX_DIR}", pattern = "\\\\.csv$"))
# library()/require() instalan solos desde el repositorio local empaquetado en el APK
webr::shim_install()
`;

export function rStatus() { return webR ? 'listo' : (ready ? 'iniciando' : 'apagado'); }

export function startR(onStatus = () => {}) {
  if (ready) return ready;
  ready = (async () => {
    onStatus('R: iniciando…');
    const mod = await import(/* @vite-ignore */ `${location.origin}/webr/webr.mjs`);
    const w = new mod.WebR({
      baseUrl: `${location.origin}/webr/`,
      repoUrl: `${location.origin}/webr-repo/`,
      channelType: mod.ChannelType.PostMessage,
      interactive: false,
    });
    await w.init();
    try { await w.FS.mkdir(EX_DIR); } catch (_) {}
    await w.evalRVoid(R_PRELUDE);
    webR = w;
    onStatus('R: listo');
    return w;
  })();
  ready.catch((e) => { ready = null; onStatus('R: error'); console.error(e); });
  return ready;
}

async function bitmapToPng(bmp) {
  const c = document.createElement('canvas');
  c.width = bmp.width; c.height = bmp.height;
  c.getContext('2d').drawImage(bmp, 0, 0);
  return c.toDataURL('image/png').split(',')[1];
}

// Los archivos viajan en base64 para admitir CSV, XLSX, RDS, PNG, etc.
const MAX_BYTES = 25 * 1024 * 1024;
function b64ToBytes(b64) {
  const bin = atob(b64); const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
  return out;
}
function bytesToB64(bytes) {
  let s = '';
  for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
  return btoa(s);
}

async function pushExchange(bridge) {
  const files = await bridge.listExchange();
  for (const [name, b64] of Object.entries(files)) {
    if (known.get(name) === b64) continue;
    await webR.FS.writeFile(`${EX_DIR}/${name}`, b64ToBytes(b64));
    known.set(name, b64);
  }
}

export async function runR(code, bridge, { width = 720, height = 504 } = {}) {
  await startR();
  const outputs = [];
  await pushExchange(bridge);
  const shelter = await new webR.Shelter();
  try {
    const cap = await shelter.captureR(code, {
      withAutoprint: true, captureStreams: true, captureConditions: false,
      captureGraphics: { width, height, bg: 'white', pointsize: 13 },
    });
    let buf = null;
    for (const o of cap.output) {
      if (o.type !== 'stdout' && /^Downloading webR package/.test(o.data)) continue; // instalación local silenciosa
      const name = o.type === 'stdout' ? 'stdout' : 'stderr';
      if (buf && buf.name === name) buf.text += o.data + '\n';
      else { buf = { type: 'stream', name, text: o.data + '\n' }; outputs.push(buf); }
    }
    for (const img of cap.images) outputs.push({ type: 'image', png: await bitmapToPng(img) });
  } catch (e) {
    outputs.push({ type: 'error', text: String(e.message || e) });
  } finally {
    shelter.purge();
  }
  try { await pullExchange(webR, bridge, known, EX_DIR, MAX_BYTES); } catch (e) { outputs.push({type:'error',text:'Sincronización R → Android: '+String(e.message || e)}); }
  return outputs;
}

export async function resetR() {
  if (!webR) return;
  await webR.evalRVoid('rm(list = setdiff(ls(globalenv()), c("qlab_share","qlab_get","qlab_list")), envir = globalenv())');
}
