#!/usr/bin/env python3
"""Coteja archivos de tipografía del APK con distribuciones ya recuperadas.
No extrae archivos de tar/zip al disco. No prueba fuentes editables ni licencia completa.
"""
import argparse
import collections
import hashlib
import io
import json
import pathlib
import tarfile
import zipfile

EXTS = {".ttf", ".otf", ".woff", ".woff2", ".afm", ".pfb", ".pfa", ".ttc"}
APK_SHA = "51afadabc67ed7bb15ff2c881db8c03e0c79c3d4ddef1d20fe620cd83f794384"

def sha(data):
    return hashlib.sha256(data).hexdigest()

def is_font(name):
    return pathlib.PurePosixPath(name).suffix.lower() in EXTS

def is_notice(name):
    base = pathlib.PurePosixPath(name).name.lower()
    return base.startswith(("license", "licence", "ofl", "copying", "notice"))

def scan_tar(data, label, index, notices):
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:*") as t:
        for member in t:
            if not member.isfile():
                continue
            if is_font(member.name):
                payload = t.extractfile(member).read()
                index[sha(payload)].append({"candidate": label, "path": member.name})
            elif is_notice(member.name):
                payload = t.extractfile(member).read()
                notices.append({"candidate": label, "path": member.name, "sha256": sha(payload)})

def inventory(apk, npm, python, webr):
    index = collections.defaultdict(list)
    notices = []
    archives = []
    with zipfile.ZipFile(npm) as z:
        manifest = json.loads(z.read("npm.json"))
        for r in manifest["rows"]:
            if r["name"] not in {"katex","mathlive"}:
                continue
            payload = z.read("npm/" + r["archive"])
            if sha(payload) != r["sha256"]:
                raise ValueError("Hash npm no coincide")
            label = r["name"] + "@" + r["version"]
            archives.append({"candidate": label, "sha256": sha(payload)})
            scan_tar(payload, label, index, notices)
    with zipfile.ZipFile(python) as z:
        manifest = json.loads(z.read("python.json"))
        r = next(r for r in manifest["rows"] if r["name"] == "matplotlib")
        payload = z.read("sdists/" + r["archive"])
        if sha(payload) != r["sha256"]:
            raise ValueError("Hash sdist no coincide")
        label = r["name"] + "@" + r["version"]
        archives.append({"candidate": label, "sha256": sha(payload)})
        scan_tar(payload, label, index, notices)
    with zipfile.ZipFile(webr) as z:
        payload = z.read("webr-0.6.1.tar.gz")
        if sha(payload) != "4835b6fe8b7955774a20b97313bb2e64bec28bc2c15ef15a63502be25b9def70":
            raise ValueError("Hash webR no coincide")
        archives.append({"candidate": "webR@0.6.1", "sha256": sha(payload)})
        scan_tar(payload, "webR@0.6.1", index, notices)
    rows, bundled = [], []
    def scan_zip(z, prefix):
        for name in sorted(z.namelist()):
            if name.endswith("/"):
                continue
            if is_font(name):
                data = z.read(name)
                digest = sha(data)
                rows.append({"path":prefix+name,"bytes":len(data),"sha256":digest,
                             "matches":index.get(digest,[])})
            elif is_notice(name) and ("matplotlib" in name or "fonts" in name.lower()):
                bundled.append({"path":prefix+name,"sha256":sha(z.read(name))})
            elif not prefix and name.endswith(".imy"):
                with zipfile.ZipFile(io.BytesIO(z.read(name))) as nested:
                    scan_zip(nested,name+"!")
    with zipfile.ZipFile(apk) as z:
        scan_zip(z,"")
    return {"schema":1,"apk_sha256":APK_SHA,"archives":archives,
            "files":len(rows),"exact_matches":sum(bool(r["matches"]) for r in rows),
            "unique_hashes":len({r["sha256"] for r in rows}),
            "rows":rows,"candidate_notices":notices,"bundled_notices":bundled,
            "limitation":"Coincidencia de bytes con artefactos candidatos, no prueba de fuentes editables, licencia íntegra, fuente original de webR ni cobertura de formatos no enumerados."}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for param in ("apk","npm","python","webr","output"):
        p.add_argument(param,type=pathlib.Path)
    a=p.parse_args()
    with a.apk.open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest() != APK_SHA:
            raise SystemExit("APK no coincide con v0.2.0 aprobada")
    result=inventory(a.apk,a.npm,a.python,a.webr)
    a.output.write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
    print({k:result[k] for k in ("files","exact_matches","unique_hashes")})

if __name__ == "__main__":
    main()
