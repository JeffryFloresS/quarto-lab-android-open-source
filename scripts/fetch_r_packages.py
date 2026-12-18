#!/usr/bin/env python3
"""Descarga paquetes R (WebAssembly) y sus dependencias desde repo.r-wasm.org
y arma un mini-repositorio CRAN local dentro de los assets de la app.
Uso: python3 scripts/fetch_r_packages.py [--dry-run]
La lista de paquetes vive en scripts/r-packages.txt"""
import os, re, sys, urllib.request, hashlib

R_MINOR = "4.6"  # webR 0.6.1 usa R 4.6.0
REPO = f"https://repo.r-wasm.org/bin/emscripten/contrib/{R_MINOR}"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "app/src/main/assets/web/webr-repo/bin/emscripten/contrib", R_MINOR)
BASE = {"R", "base", "compiler", "datasets", "grDevices", "graphics", "grid", "methods",
        "parallel", "splines", "stats", "stats4", "tcltk", "tools", "utils", "webr"}

def parse(txt):
    pk = {}
    for block in txt.strip().split("\n\n"):
        fields, key = {}, None
        for line in block.splitlines():
            if line[:1].isspace() and key:
                fields[key] += " " + line.strip()
            elif ":" in line:
                key, val = line.split(":", 1); fields[key] = val.strip()
        if "Package" in fields:
            pk[fields["Package"]] = (fields, block)
    return pk

def deps(fields):
    out = []
    for f in ("Depends", "Imports"):
        for d in fields.get(f, "").split(","):
            n = re.sub(r"\(.*?\)", "", d).strip()
            if n and n not in BASE:
                out.append(n)
    return out

def main():
    dry = "--dry-run" in sys.argv
    wanted = [l.strip() for l in open(os.path.join(ROOT, "scripts/r-packages.txt"))
              if l.strip() and not l.startswith("#")]
    print("Descargando índice", REPO)
    idx = parse(urllib.request.urlopen(REPO + "/PACKAGES").read().decode())
    todo, seen = list(wanted), []
    while todo:
        p = todo.pop()
        if p in seen: continue
        if p not in idx: sys.exit(f"Paquete no disponible en webR: {p}")
        seen.append(p); todo += deps(idx[p][0])
    print(f"{len(seen)} paquetes (con dependencias)")
    if dry:
        print(" ".join(sorted(seen))); return
    os.makedirs(OUT, exist_ok=True)
    blocks, total = [], 0
    for p in sorted(seen):
        fields, block = idx[p]
        fn = fields.get("File", f"{p}_{fields['Version']}.tgz")
        dst = os.path.join(OUT, fn)
        if not os.path.exists(dst):
            data = urllib.request.urlopen(f"{REPO}/{fn}").read()
            md5 = fields.get("MD5sum")
            if md5 and hashlib.md5(data).hexdigest() != md5:
                sys.exit(f"MD5 incorrecto en {fn}")
            open(dst, "wb").write(data)
        total += os.path.getsize(dst); blocks.append(block)
        print(f"  {fn}")
    open(os.path.join(OUT, "PACKAGES"), "w").write("\n\n".join(blocks) + "\n")
    print(f"Total: {total/1e6:.1f} MB en {OUT}")

if __name__ == "__main__":
    main()
