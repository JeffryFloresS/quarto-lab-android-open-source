#!/usr/bin/env bash
# Prepara todo lo necesario para compilar: bundle web, webR y paquetes R offline.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/web" && npm ci && npm test && npm run build
"$ROOT/scripts/fetch_webr.sh"
python3 "$ROOT/scripts/fetch_r_packages.py"
echo "Listo. Ahora: ./gradlew assembleDebug"
