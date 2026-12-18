#!/usr/bin/env python3
"""Indexa recetas, parches y declaraciones de toolchain de webR 0.6.1.
No ejecuta Make, no resuelve expresiones dinámicas ni afirma inclusión binaria.
"""
import argparse
import hashlib
import io
import json
import pathlib
import re
import tarfile
import zipfile

SOURCE_SHA="1a83e4444a3caf98a316b2daf6c269ccb79e19eed5af33eb148ea61b79f7c9b6"
REV="8fc4ecf3f7526dfc30c4c1780796e3b293b334ee"
BLOBS={"R/R-VERSION":"6016e8addc4d0ea9fab0f803ecb49f93541fd44f","R/Makefile":"ec500c83058852d919c58cf52314fbb03eb918c2","Dockerfile":"139506cc171e76927ceccc428e8face276acaf2c","libs/Makefile":"eb29493c44d08626dccc850043ce7da1b8c21f0b","patches/R-4.6.0/series":"c8a2ab502651f7a1fa9fb5a4722da66548a5eb0a","configure":"542c759a87dd3268945126b8a2bd5afc4ce2ff7b"}
def sha(b):return hashlib.sha256(b).hexdigest()
def git_blob(b):return hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()
def inventory(data):
    if sha(data)!=SOURCE_SHA:raise ValueError("Unexpected source archive")
    with tarfile.open(fileobj=io.BytesIO(data),mode="r:gz") as t:
        root="webr-0.6.1/"
        files={m.name[len(root):]:m for m in t.getmembers() if m.isfile() and m.name.startswith(root)}
        def read(p):return t.extractfile(files[p]).read()
        verified={}
        for path,expected in BLOBS.items():
            got=git_blob(read(path))
            if got!=expected:raise ValueError("Official Git blob mismatch: "+path)
            verified[path]=got
        recipes=[]
        dirs=sorted({n.split("/")[2] for n in files if n.startswith("libs/recipes/")})
        for name in dirs:
            paths=sorted(n for n in files if n.startswith("libs/recipes/"+name+"/"))
            row={"name":name,"files":[{"path":p,"sha256":sha(read(p))} for p in paths],"declarations":[],"target_roles":[]}
            for p in paths:
                if not p.endswith(".mk"):continue
                for line in read(p).decode().splitlines():
                    if re.search(r"^\w*(?:VERSION|URL|TARBALL|FILE_NAME|SHORT)\s*[:?+]?=",line) or ("https://" in line or "http://" in line or "--use-port" in line):
                        row["declarations"].append({"path":p,"line":line.strip()})
                    if re.search(r"^(DEFAULT_WASM|OPTIONAL_WASM|WASM_LAZY_VFS|WASM_VFS)",line):
                        row["target_roles"].append(line.strip())
            recipes.append(row)
        patches=[]
        dirs=sorted({n.split("/")[1] for n in files if n.startswith("patches/")})
        for name in dirs:
            prefix="patches/"+name+"/";paths=sorted(n for n in files if n.startswith(prefix))
            ordered=[line.split()[0] for line in read(prefix+"series").decode().splitlines() if line.strip() and not line.lstrip().startswith("#")] if prefix+"series" in files else []
            missing=[p for p in ordered if prefix+p not in files]
            if missing:raise ValueError("Missing series entries: "+str(missing))
            patches.append({"component":name,"series":ordered,"files":[{"path":p,"sha256":sha(read(p))} for p in paths]})
        tool_paths=[p for p in ["configure","Dockerfile","Makefile","libs/Makefile","R/Makefile","R/R-VERSION",".github/workflows/deploy.yml",".github/workflows/test-libs.yml"] if p in files]
        toolchain=[]
        for p in tool_paths:
            lines=[l.strip() for l in read(p).decode().splitlines() if re.search(r"emsdk|emscripten|flang|rustup|LLVM|FORTRAN|FC_VERSION|WEBRCI_SHA|MAKE_LIBS_TARGET|DEFAULT_WASM|OPTIONAL_WASM|^ARG BASE",l,re.I)]
            toolchain.append({"path":p,"sha256":sha(read(p)),"declarations":lines})
        return {"schema":1,"source_revision":REV,"source_sha256":sha(data),"verified_git_blobs":verified,"recipes":recipes,"patches":patches,"toolchain":toolchain,
                "limitation":"Recipe declarations and patch series in candidate archive. Six files match official Git blobs. Not proof of all archive bytes, actual build flags, external archive versions, inclusion or static linkage in APK. Image tags and nightly toolchains can be mutable."}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("sources",type=pathlib.Path);p.add_argument("output",type=pathlib.Path);a=p.parse_args()
    with zipfile.ZipFile(a.sources) as z:data=z.read("archives/webr-0.6.1-source.tar.gz")
    result=inventory(data);a.output.write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n")
    print("recipes",len(result["recipes"]),"patch groups",len(result["patches"]),"series patches",sum(len(x["series"]) for x in result["patches"]))
    print("default", [r["name"] for r in result["recipes"] if any(x.startswith("DEFAULT_WASM") for x in r["target_roles"])])
    print("optional", [r["name"] for r in result["recipes"] if any(x.startswith("OPTIONAL_WASM") for x in r["target_roles"])])
if __name__=="__main__":main()
