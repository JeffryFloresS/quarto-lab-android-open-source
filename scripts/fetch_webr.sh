#!/usr/bin/env bash
# Descarga webR (R en WebAssembly) y lo copia a los assets de la app para uso 100% offline.
set -euo pipefail
WEBR_VERSION="${WEBR_VERSION:-0.6.1}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DEST="$ROOT/app/src/main/assets/web/webr"
if [ -f "$DEST/R.wasm" ] && [ "$(cat "$DEST/VERSION" 2>/dev/null)" = "$WEBR_VERSION-android1" ]; then
  echo "webR $WEBR_VERSION ya está en $DEST"; exit 0
fi
TMP="$(mktemp -d)"
curl -fsSL -o "$TMP/webr.tgz" "https://github.com/r-wasm/webr/releases/download/v${WEBR_VERSION}/webr-${WEBR_VERSION}.tar.gz"
tar xzf "$TMP/webr.tgz" -C "$TMP"
rm -rf "$DEST"; mkdir -p "$DEST"
SRC="$TMP/webr-${WEBR_VERSION}"
cp -r "$SRC/R.wasm" "$SRC/R.js" "$SRC/webr.mjs" "$SRC/webr-worker.js" "$SRC"/*.so "$SRC/vfs" "$DEST/"
# Android (AAPT) descomprime los assets *.gz y les quita la extensión al empaquetar el APK,
# así que webR no encontraría "*.data.gz". Se descomprimen aquí y se marca gzip=false.
python3 - "$DEST" <<'PY'
import gzip, json, os, sys
n = 0
for root, _, files in os.walk(sys.argv[1]):
    for f in files:
        if not f.endswith(".data.gz"):
            continue
        gz = os.path.join(root, f)
        with gzip.open(gz) as src, open(gz[:-3], "wb") as dst:
            dst.write(src.read())
        os.remove(gz)
        meta = gz[:-len(".data.gz")] + ".js.metadata"
        m = json.load(open(meta))
        m["gzip"] = False
        json.dump(m, open(meta, "w"))
        n += 1
print(f"{n} imágenes .data.gz descomprimidas para Android")
PY
echo "$WEBR_VERSION-android1" > "$DEST/VERSION"
rm -rf "$TMP"
du -sh "$DEST"
