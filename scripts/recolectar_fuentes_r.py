#!/usr/bin/env python3
"""Recover upstream R source candidates for a pinned APK inventory.
Never executes or extracts archives. A version match is NOT proof of corresponding source.
"""
import argparse, concurrent.futures, hashlib, json, pathlib, re, tarfile, urllib.request
from urllib.error import HTTPError, URLError
from auditar_licencias_apk import dcf

def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def fetch(url, target, limit=150*1024*1024):
    temporary=target.with_suffix('.part')
    try:
        req=urllib.request.Request(url,headers={'User-Agent':'QuartoLab-license-audit/0.2.0'})
        with urllib.request.urlopen(req,timeout=40) as res,temporary.open('wb') as f:
            if not res.geturl().startswith('https://'):
                raise ValueError('Insecure redirect')
            size=0
            while chunk:=res.read(1024*1024):
                size+=len(chunk)
                if size>limit: raise ValueError('Archive exceeds limit')
                f.write(chunk)
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)

def inspect_package(path, name, version, prefix=None):
    with tarfile.open(path,'r:gz') as t:
        member=t.getmember((prefix or name)+'/DESCRIPTION')
        if not member.isfile() or member.size>1024*1024:
            raise ValueError('Invalid DESCRIPTION')
        row=dcf(t.extractfile(member).read().decode('utf-8',errors='replace'))[0]
        if row.get('Package')!=name or row.get('Version')!=version:
            raise ValueError('Package/version mismatch')
        notices=[m.name for m in t if m.isfile() and re.search(r'(^|/)(LICENSE|LICENCE|COPYING|NOTICE|COPYRIGHT)([._-].*)?$',m.name,re.I)]
        return {'source_license_declared':row.get('License'), 'notice_paths':notices}

def get_package(row, folder):
    n,v=row['name'],row['version']
    if not re.fullmatch(r'[A-Za-z][A-Za-z0-9.]*',n) or not re.fullmatch(r'[0-9][0-9.-]*',v):
        raise ValueError('Invalid package name/version')
    name=f'{n}_{v}.tar.gz'
    dst=folder/name
    base='https://cran.r-project.org/src/contrib/'
    errors=[]
    for url in (base+name,base+'Archive/'+n+'/'+name):
        try:
            fetch(url,dst)
            metadata=inspect_package(dst,n,v)
            return {'name':n,'version':v,'binary_sha256':row['sha256'],'source_candidate_url':url,'source_sha256':sha(dst),'size_bytes':dst.stat().st_size,**metadata,'status':'version_matched_upstream_candidate_not_correspondence_verified'}
        except (HTTPError,URLError,TimeoutError,ValueError,tarfile.TarError,KeyError,OSError) as e:
            dst.unlink(missing_ok=True)
            errors.append(f'{type(e).__name__}: {str(e)[:250]}')
    # Development versions absent from CRAN. These are version-matched upstream
    # candidates from before the binary build date, NOT verified build revisions.
    development = {
        ('nloptr','2.2.1.9000'): ('astamm/nloptr','5fd8ea7e4e93c71beea99fc125ee523e99cdf502'),
        ('vroom','1.7.1.9000'): ('tidyverse/vroom','56e0ce23bd40de8acc3daacc0e85924b7c18d766'),
    }
    if (n,v) in development:
        repo,commit=development[n,v]
        url=f'https://github.com/{repo}/archive/{commit}.tar.gz'
        try:
            fetch(url,dst)
            metadata=inspect_package(dst,n,v,repo.split('/')[-1]+'-'+commit)
            return {'name':n,'version':v,'binary_sha256':row['sha256'],'source_candidate_url':url,'source_candidate_commit':commit,'source_sha256':sha(dst),'size_bytes':dst.stat().st_size,**metadata,'status':'version_matched_upstream_candidate_not_correspondence_verified'}
        except (HTTPError,URLError,TimeoutError,ValueError,tarfile.TarError,KeyError,OSError) as e:
            dst.unlink(missing_ok=True)
            errors.append(f'{type(e).__name__}: {str(e)[:250]}')
    return {'name':n,'version':v,'binary_sha256':row['sha256'],'status':'not_recovered','errors':errors}

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('inventory',type=pathlib.Path)
    a.add_argument('--output',type=pathlib.Path,required=True)
    ns=a.parse_args()
    inv=json.loads(ns.inventory.read_text())
    if inv['apk']['sha256']!='51afadabc67ed7bb15ff2c881db8c03e0c79c3d4ddef1d20fe620cd83f794384':
        raise ValueError('Unexpected APK inventory')
    ns.output.mkdir(parents=True,exist_ok=True)
    folder=ns.output/'archives';folder.mkdir(exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        records=list(pool.map(lambda row:get_package(row,folder),inv['r_packages']))
    core=[]
    for name,url,required in [('R-4.6.0.tar.gz','https://cran.r-project.org/src/base/R-4/R-4.6.0.tar.gz','R-4.6.0/VERSION'),('webr-0.6.1-source.tar.gz','https://github.com/r-wasm/webr/archive/refs/tags/v0.6.1.tar.gz','webr-0.6.1/README.md')]:
        out=folder/name
        try:
            fetch(url,out)
            with tarfile.open(out,'r:gz') as t:
                if not t.getmember(required).isfile(): raise ValueError('Expected member missing')
            core.append({'archive':name,'url':url,'sha256':sha(out),'size_bytes':out.stat().st_size,'status':'upstream_candidate_not_correspondence_verified'})
        except (HTTPError,URLError,TimeoutError,ValueError,tarfile.TarError,KeyError,OSError) as e:
            out.unlink(missing_ok=True)
            core.append({'archive':name,'url':url,'status':'not_recovered','error':f'{type(e).__name__}: {str(e)[:250]}'})
    result={'schema':1,'apk_sha256':inv['apk']['sha256'],'packages':records,'core':core,'limitations':['Archives are upstream candidates, not proof of exact webR build source.','Review r-wasm toolchain, patches, build recipes, native libraries, and all license texts before distribution.']}
    (ns.output/'provenance.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    ok=sum('source_sha256' in r for r in records)
    print(f'Recovered {ok}/{len(records)} version-matched upstream R package candidates')
    print(f'Core archives recovered: {sum("sha256" in r for r in core)}/{len(core)}')
    if ok!=len(records) or any('sha256' not in r for r in core): raise SystemExit(2)

if __name__=='__main__':main()
