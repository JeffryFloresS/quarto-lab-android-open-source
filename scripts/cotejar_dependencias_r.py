#!/usr/bin/env python3
"""Contrasta dependencias declaradas del repositorio R de la APK y candidatos fuente.
No ejecuta R, extrae archivos al disco ni prueba la correspondencia de compilación.
"""
import argparse
import hashlib
import io
import json
import pathlib
import re
import tarfile
import zipfile

APK_SHA="51afadabc67ed7bb15ff2c881db8c03e0c79c3d4ddef1d20fe620cd83f794384"
PREFIX="assets/web/webr-repo/bin/emscripten/contrib/4.6/"
VFS="assets/web/webr/vfs/usr/lib/R/library/"
FIELDS=("Depends","Imports","LinkingTo","Suggests","Enhances")
HARD=("Depends","Imports")
def sha(b):return hashlib.sha256(b).hexdigest()
def dcf(b):
    rows=[]; row={}; key=None
    for line in b.decode("utf-8",errors="strict").splitlines()+[""]:
        if not line.strip():
            if row:rows.append(row);row={};key=None
        elif line[0].isspace() and key:
            row[key]+=" "+line.strip()
        else:
            key,val=line.split(":",1)
            if key in row:raise ValueError("Duplicate DCF field: "+key)
            row[key]=val.strip()
    return rows
def deps(row,field):
    result=[]
    for item in row.get(field,"").split(","):
        if not item.strip():continue
        m=re.fullmatch(r"\s*([A-Za-z][A-Za-z0-9.]*)\s*(?:\(\s*(>=|<=|==|!=|>|<)\s*([0-9][0-9.-]*)\s*\))?\s*",item)
        if not m:raise ValueError("Unparsed dependency: "+item)
        result.append(m.groups())
    return sorted(result)
def version(v):
    return tuple(map(int,re.split(r"[.-]",v)))
def satisfies(actual,op,required):
    if op is None:return True
    a,b=version(actual),version(required)
    n=max(len(a),len(b));a+=(0,)*(n-len(a));b+=(0,)*(n-len(b))
    return {"==":a==b,">=":a>=b,"<=":a<=b,">":a>b,"<":a<b,"!=":a!=b}[op]
def metadata(t,pkg):
    matches=[m for m in t.getmembers() if m.isfile() and m.name.count("/")==1 and m.name.endswith("/DESCRIPTION")]
    if len(matches)!=1:raise ValueError("Ambiguous DESCRIPTION for "+pkg)
    row=dcf(t.extractfile(matches[0]).read())
    if len(row)!=1 or row[0].get("Package")!=pkg:raise ValueError("Wrong DESCRIPTION: "+pkg)
    return row[0]
def description_summary(row):
    return {k:deps(row,k) for k in FIELDS}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("apk",type=pathlib.Path);p.add_argument("sources",type=pathlib.Path);p.add_argument("out",type=pathlib.Path)
    a=p.parse_args()
    with a.apk.open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=APK_SHA:raise ValueError("Unexpected APK")
    with zipfile.ZipFile(a.apk) as z,zipfile.ZipFile(a.sources) as src:
        prov=json.loads(src.read("provenance.json"))
        if prov["apk_sha256"]!=APK_SHA:raise ValueError("Source inventory APK mismatch")
        records={r["name"]:r for r in prov["packages"]}
        idx=z.read(PREFIX+"PACKAGES"); listed=dcf(idx)
        if len({i["Package"] for i in listed})!=len(listed):raise ValueError("Duplicate package index")
        expected={PREFIX+i["File"] for i in listed};actual={n for n in z.namelist() if n.startswith(PREFIX) and n.endswith(".tgz")}
        if expected!=actual or set(records)!={i["Package"] for i in listed}:raise ValueError("Package set mismatch")
        core={r["archive"]:r for r in prov["core"]}
        rb=src.read("archives/R-4.6.0.tar.gz")
        if sha(rb)!=core["R-4.6.0.tar.gz"]["sha256"]:raise ValueError("R source hash mismatch")
        with tarfile.open(fileobj=io.BytesIO(rb),mode="r:gz") as t:
            base={}
            engine=t.extractfile("R-4.6.0/VERSION").read().decode().strip()
            if engine!="4.6.0":raise ValueError("Core version mismatch")
            for member in t.getmembers():
                if re.fullmatch(r"R-4.6.0/src/library/[^/]+/DESCRIPTION(?:\.in)?",member.name) and member.isfile():
                    r=dcf(t.extractfile(member).read())[0]
                    base[r["Package"]]={"version":engine if r["Version"]=="@VERSION@" else r["Version"],"version_template":r["Version"],"source_path":member.name}
        vfs={n[len(VFS):].split("/")[0].split(".")[0] for n in z.namelist() if n.startswith(VFS)}
        versions={i["Package"]:i["Version"] for i in listed}
        rows=[]
        for i in listed:
            name=i["Package"];ver=i["Version"];blob=z.read(PREFIX+i["File"])
            if hashlib.md5(blob).hexdigest()!=i["MD5sum"]:raise ValueError("Index MD5 mismatch "+name)
            r=records[name]
            if sha(blob)!=r["binary_sha256"] or ver!=r["version"]:raise ValueError("Binary provenance mismatch "+name)
            candidate=src.read("archives/"+name+"_"+ver+".tar.gz")
            if sha(candidate)!=r["source_sha256"]:raise ValueError("Candidate archive hash mismatch "+name)
            with tarfile.open(fileobj=io.BytesIO(blob),mode="r:gz") as t:
                binary=metadata(t,name)
                native=[m.name for m in t.getmembers() if m.isfile() and m.name.endswith((".so",".wasm",".a"))]
                notice=[{"path":m.name,"sha256":sha(t.extractfile(m).read())} for m in t.getmembers() if m.isfile() and re.search(r"(^|/)(LICENSE|LICENCE|COPYING|NOTICE|COPYRIGHT)([._-].*)?$",m.name,re.I)]
            with tarfile.open(fileobj=io.BytesIO(candidate),mode="r:gz") as t:source=metadata(t,name)
            if binary["Version"]!=ver or source["Version"]!=ver:raise ValueError("DESCRIPTION version mismatch "+name)
            checks=[]
            for field in ("Depends","Imports","LinkingTo"):
                for dep,op,req in deps(binary,field):
                    if dep=="R":scope,observed="engine","4.6.0"
                    elif dep in versions:scope,observed="packaged",versions[dep]
                    elif dep in base and dep in vfs:scope,observed="core-candidate",base[dep]["version"]
                    else:scope,observed="unresolved",None
                    checks.append({"field":field,"name":dep,"operator":op,"required":req,"scope":scope,"observed":observed,"satisfies":satisfies(observed,op,req) if observed else False})
            rows.append({"name":name,"version":ver,"binary_sha256":sha(blob),"source_sha256":sha(candidate),
                         "index_dependencies":description_summary(i),"binary_dependencies":description_summary(binary),
                         "source_dependencies":description_summary(source),"dependency_checks":checks,
                         "license":{"index":i.get("License"),"binary":binary.get("License"),"source":source.get("License")},
                         "built":binary.get("Built"),"native_paths":native,"binary_notice_candidates":notice})
        out={"schema":1,"apk_sha256":APK_SHA,"index_sha256":sha(idx),"package_count":len(rows),"core_from_source":base,"core_vfs_paths":sorted(vfs),"packages":rows,
             "limitation":"Dependency fields of binary/index/source only, not dynamic loading or linked code. Core versions inferred from R source candidate and APK VFS names, not individual runtime metadata. LinkingTo is build-time. Suggests/Enhances are not required closure. No proof of exact source correspondence."}
        a.out.write_text(json.dumps(out,separators=(",",":"),ensure_ascii=False)+"\n")
        print("packages",len(rows),"dependency checks",sum(len(r["dependency_checks"]) for r in rows))
        print("unresolved",[(r["name"],c) for r in rows for c in r["dependency_checks"] if not c["satisfies"]])
        print("index vs binary",[(r["name"],f) for r in rows for f in FIELDS if r["index_dependencies"][f]!=r["binary_dependencies"][f]])
        print("source vs binary",[(r["name"],f) for r in rows for f in FIELDS if r["source_dependencies"][f]!=r["binary_dependencies"][f]])
        print("license differences",[(r["name"],r["license"]) for r in rows if len(set(r["license"].values()))>1])
if __name__=="__main__":main()
