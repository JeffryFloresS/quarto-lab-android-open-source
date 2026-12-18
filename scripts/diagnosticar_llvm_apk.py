#!/usr/bin/env python3
"""Preserva diagnóstico de objetos Git LLVM; no certifica ni publica fuentes."""
import argparse
import hashlib
import json
import pathlib
import subprocess
import tempfile
from recolectar_llvm_apk import REV,TREE,GIT_URL,BLOBS,blob_sha

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--output",type=pathlib.Path,required=True);a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="llvm-diagnostic-") as tmp:
        def git(*args):return subprocess.check_output(["git","-C",tmp,*args])
        git("init","--bare","--quiet")
        git("fetch","--depth=1","--no-tags",GIT_URL,REV)
        revision=git("rev-parse","FETCH_HEAD").decode().strip()
        tree=git("rev-parse","FETCH_HEAD^{tree}").decode().strip()
        rows=[]
        for name,expected in BLOBS.items():
            obj=git("rev-parse",f"FETCH_HEAD:{name}").decode().strip()
            data=git("cat-file","blob",obj)
            computed=blob_sha(data)
            raw=a.output/(name.replace("/","_")+".observed")
            raw.write_bytes(data)
            rows.append({"path":name,"expected_blob":expected,"tree_blob":obj,"computed_blob":computed,"sha256":hashlib.sha256(data).hexdigest(),"bytes":len(data),"artifact_file":raw.name,"matches":expected==obj==computed})
    result={"expected_revision":REV,"revision":revision,"expected_tree":TREE,"tree":tree,"rows":rows,
            "all_match":revision==REV and tree==TREE and all(r["matches"] for r in rows),
            "limitation":"Only selected objects; not corresponding source proof. Preserve mismatch as evidence."}
    (a.output/"diagnostico-llvm.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))
    if not result["all_match"]:raise SystemExit(2)
if __name__=="__main__":main()
