#!/usr/bin/env bash
# Comparar dos APK locales. No instala ni modifica componentes.
set -euo pipefail
if [[ $# != 2 ]]; then echo "Uso: $0 original.apk candidata.apk" >&2; exit 2; fi
: "${ANDROID_HOME:?Defina ANDROID_HOME}"
TOOLS="$ANDROID_HOME/build-tools/35.0.0"
[[ -x "$TOOLS/apksigner" && -x "$TOOLS/aapt" ]] || { echo "Faltan Android Build Tools 35.0.0" >&2; exit 2; }
old="$1"; new="$2"
cert() { "$TOOLS/apksigner" verify --print-certs "$1" | grep -E '^Signer #[0-9]+ certificate SHA-256 digest:' | sort; }
badging() { "$TOOLS/aapt" dump badging "$1" | sed -n '1p'; }
id() { badging "$1" | sed -n "s/^package: name='\([^']*\)'.*/\1/p"; }
code() { badging "$1" | sed -n "s/.*versionCode='\([0-9]*\)'.*/\1/p"; }
old_id=$(id "$old"); new_id=$(id "$new")
[[ "$old_id" == "dev.jeffry.quartolab" && "$new_id" == "$old_id" ]] || { echo "Identidad de aplicación incompatible" >&2; exit 1; }
old_cert=$(cert "$old"); new_cert=$(cert "$new")
[[ -n "$old_cert" && "$old_cert" == "$new_cert" ]] || { echo "Certificado diferente: no actualice" >&2; exit 1; }
old_code=$(code "$old"); new_code=$(code "$new")
[[ "$old_code" =~ ^[0-9]+$ && "$new_code" =~ ^[0-9]+$ && "$new_code" -gt "$old_code" ]] || { echo "versionCode no aumenta" >&2; exit 1; }
sha256sum "$old" "$new"
printf '%s\n' "$new_cert"
echo "Identidad, certificados actuales y versionCode coinciden con la política de actualización. Prueba de migración física y respaldo todavía necesarios."
