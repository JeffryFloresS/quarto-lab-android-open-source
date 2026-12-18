#!/usr/bin/env python3
"""Recupera candidatos cronológicos R y cinco archivos de recetas webR.
No ejecuta ni extrae fuentes. Versiones de recetas no prueban enlace en APK.
"""
import argparse
import hashlib
import json
import pathlib
import tarfile
import re
from recolectar_fuentes_r import fetch,inspect_package,sha

LIBS=[
 ("pcre2","10.39","https://github.com/PhilipHazel/pcre2/releases/download/pcre2-10.39/pcre2-10.39.tar.gz","pcre2-10.39","default"),
 ("xz","5.2.5","https://tukaani.org/xz/xz-5.2.5.tar.gz/download","xz-5.2.5","default"),
 ("gdal","3.8.1","https://github.com/OSGeo/gdal/releases/download/v3.8.1/gdal-3.8.1.tar.gz","gdal-3.8.1","VFS data path"),
 ("proj","9.2.0","https://github.com/OSGeo/PROJ/releases/download/9.2.0/proj-9.2.0.tar.gz","proj-9.2.0","VFS data path"),
 ("udunits","2.2.28","https://downloads.unidata.ucar.edu/udunits/2.2.28/udunits-2.2.28.tar.gz","udunits-2.2.28","VFS data path"),
]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("candidates",type=pathlib.Path);p.add_argument("--mode",choices=["r","webr"],required=True);p.add_argument("--output",type=pathlib.Path,required=True);a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=True);rows=[]
    if a.mode=="r":
        for r in json.loads(a.candidates.read_text())["rows"]:
            n,v=r["name"],r["version"]
            dst=a.output/f"{n}_{v}.tar.gz";base="https://cran.r-project.org/src/contrib/"
            errors=[]
            for url in (base+dst.name,base+"Archive/"+n+"/"+dst.name):
                try:
                    fetch(url,dst)
                    info=inspect_package(dst,n,v)
                    rows.append({**r,"url":url,"archive":dst.name,"sha256":sha(dst),"bytes":dst.stat().st_size,**info,"status":"candidate_recovered"})
                    break
                except Exception as e:
                    dst.unlink(missing_ok=True);errors.append(str(e)[:300])
            else:rows.append({**r,"status":"not_recovered","errors":errors})
    else:
        for name,version,url,root,role in LIBS:
            ext=".tar.xz" if ".tar.xz" in url else ".tar.gz"
            dst=a.output/(name+"-"+version+ext)
            r={"name":name,"version":version,"url":url,"recipe_role":role}
            try:
                fetch(url,dst)
                with tarfile.open(dst,"r:*") as t:
                    roots={m.name.removeprefix("./").split("/")[0] for m in t if m.name not in (".","./")}
                    if roots!={root}:raise ValueError("Unexpected roots: "+str(roots))
                    notices=[m.name for m in t if m.isfile() and re.search(r"(^|/)(LICENSE|LICENCE|COPYING|NOTICE|COPYRIGHT)([._-].*)?$",m.name,re.I)]
                rows.append({**r,"archive":dst.name,"sha256":sha(dst),"bytes":dst.stat().st_size,"notice_paths":notices,"status":"candidate_recovered"})
            except Exception as e:
                dst.unlink(missing_ok=True);rows.append({**r,"status":"not_recovered","error":str(e)[:300]})
    result={"mode":a.mode,"rows":rows,"limitation":"Version-matched upstream candidates only; no proof of exact build input or corresponding source."}
    (a.output/"manifest.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))
    if any(r["status"]!="candidate_recovered" for r in rows):raise SystemExit(2)
if __name__=="__main__":main()
