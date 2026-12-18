#!/usr/bin/env python3
"""Recupera candidato LLVM por revisión declarada en nota .comment del APK.
Verifica blobs seleccionados, sin compilar ni ejecutar el código descargado.
"""
import argparse
import hashlib
import json
import pathlib
import shutil
import subprocess
import tempfile
import tarfile
import urllib.request

REV="d8003a456d14a3deb8054cdaa529ffbf02d9b262"
URL=f"https://codeload.github.com/llvm/llvm-project/tar.gz/{REV}"
TREE="e4af973fdec66e0ca51072c68b1a85a1b24297e0"
GIT_URL="https://github.com/llvm/llvm-project.git"
BLOBS={
 "libcxx/LICENSE.TXT":"e159d283443f92ac78b964d2bcce8f95d5d445",
 "libcxxabi/LICENSE.TXT":"b75c0441bcd5be32b5a07e2a1ffc7e67b6d99f16",
 "libunwind/LICENSE.TXT":"1e3120621caeb62648745a42f7a9a25d1e2731ab",
 "llvm/LICENSE.TXT":"fa6ac540007032cbd0ec772a1c72e6cb5527a4fe",
 "libcxx/include/__config":"adff13e714cb642a1ef7a9749942ef42d90e1aa0",
}
def blob_sha(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()
def verify(path):
    checked={}
    root=f"llvm-project-{REV}/"
    with tarfile.open(path,"r|gz") as t:
        for member in t:
            if member.name == root.rstrip("/") and member.isdir():
                continue
            if not member.name.startswith(root):
                raise ValueError("Unexpected archive root: "+member.name)
            name=member.name[len(root):]
            if name not in BLOBS:
                continue
            if not member.isfile() or name in checked:
                raise ValueError("Unexpected member: "+name)
            data=t.extractfile(member).read()
            if blob_sha(data)!=BLOBS[name]:
                raise ValueError(f"Blob mismatch: {name}: got {blob_sha(data)}, expected {BLOBS[name]}")
            checked[name]={"git_blob":BLOBS[name],"sha256":hashlib.sha256(data).hexdigest()}
    if set(checked)!=set(BLOBS):
        raise ValueError("Missing blobs: "+str(set(BLOBS)-set(checked)))
    return checked
def download_git(path):
    """Fetch exact Git objects (no working tree, checkout, hooks or source execution)."""
    with tempfile.TemporaryDirectory(prefix="llvm-audit-") as tmp:
        def git(*args):
            return subprocess.check_output(["git","-C",tmp,*args])
        git("init","--bare","--quiet")
        git("fetch","--depth=1","--no-tags",GIT_URL,REV)
        if git("rev-parse","FETCH_HEAD").decode().strip()!=REV:
            raise ValueError("Fetched revision differs")
        if git("rev-parse","FETCH_HEAD^{tree}").decode().strip()!=TREE:
            raise ValueError("Fetched tree differs")
        for name,expected in BLOBS.items():
            obj=git("rev-parse",f"FETCH_HEAD:{name}").decode().strip()
            data=git("cat-file","blob",obj)
            actual=blob_sha(data)
            independent=subprocess.check_output(["git","-C",tmp,"hash-object","--stdin"],input=data).decode().strip()
            print(f"{name}: tree={obj}, calculated={actual}, git_hash_object={independent}, expected={expected}",flush=True)
            if not (obj==actual==independent==expected):
                raise ValueError(f"Git object mismatch: {name}: {obj}, {actual}, {independent} != {expected}")
        git("archive","--format=tar.gz",f"--prefix=llvm-project-{REV}/",
            f"--output={path.resolve()}","FETCH_HEAD")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=pathlib.Path,required=True)
    p.add_argument("--git",action="store_true",help="Fetch exact Git revision instead of codeload")
    a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=True)
    archive=a.output/f"llvm-project-{REV}.tar.gz"
    temp=archive.with_suffix(".partial")
    if a.git:
        download_git(temp)
    else:
        with urllib.request.urlopen(urllib.request.Request(URL,headers={"User-Agent":"Quarto-Lab-source-audit"}),timeout=120) as response,temp.open("wb") as out:
            shutil.copyfileobj(response,out)
    checked=verify(temp)
    with temp.open("rb") as f:
        digest=hashlib.file_digest(f,"sha256").hexdigest()
    temp.rename(archive)
    result={"revision":REV,"url":GIT_URL if a.git else URL,"method":"git-fetch-and-archive" if a.git else "codeload","archive":archive.name,"sha256":digest,"bytes":archive.stat().st_size,
            "verified_blobs":checked,"limitation":"Selected Git blob hashes verified, not entire tree or exact compiler build; this archive alone is not corresponding source proof."}
    (a.output/"llvm.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))
if __name__=="__main__":
    main()
