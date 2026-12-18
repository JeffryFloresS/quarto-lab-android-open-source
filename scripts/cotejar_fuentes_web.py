#!/usr/bin/env python3
"""Cotejo estático de webR y archivos npm del lockfile.
No instala paquetes, no ejecuta código ni extrae miembros de tar.
"""
import argparse
import base64
import gzip
import hashlib
import io
import json
import pathlib
import re
import tarfile
import urllib.parse
import urllib.request

WEBR_URL='https://github.com/r-wasm/webr/releases/download/v0.6.1/webr-0.6.1.tar.gz'
WEBR_SHA256='4835b6fe8b7955774a20b97313bb2e64bec28bc2c15ef15a63502be25b9def70'
LIMIT=300*1024*1024

def sha(data):
    return hashlib.sha256(data).hexdigest()

def info(data):
    return {'sha256':sha(data),'bytes':len(data)}

def fetch(url):
    req=urllib.request.Request(url,headers={'User-Agent':'Quarto-Lab-source-audit/0.2.0'})
    with urllib.request.urlopen(req,timeout=90) as r:
        if urllib.parse.urlsplit(r.url).scheme!='https':
            raise ValueError('Se exige HTTPS')
        data=r.read(LIMIT+1)
    if len(data)>LIMIT:
        raise ValueError('Archivo demasiado grande')
    return data

def entries(data, prefix):
    result={}
    with tarfile.open(fileobj=io.BytesIO(data),mode='r:gz') as tar:
        for x in tar:
            name=x.name.removeprefix('./')
            if not name.startswith(prefix+'/') or not x.isfile():
                continue
            path=name[len(prefix)+1:]
            if not path or '..' in pathlib.PurePosixPath(path).parts or path in result:
                raise ValueError('Ruta duplicada o inválida: '+path)
            f=tar.extractfile(x)
            if f is None or x.size>LIMIT:
                raise ValueError('Miembro inválido')
            result[path]=f.read()
    return result

def webr_expected(raw):
    src=entries(raw,'webr-0.6.1')
    required={'R.wasm','R.js','webr.mjs','webr-worker.js'}
    if not required<=src.keys():
        raise ValueError('Estructura webR no reconocida')
    files={p:d for p,d in src.items() if p in required or ('/' not in p and p.endswith('.so')) or p.startswith('vfs/')}
    for p in list(files):
        if not p.endswith('.data.gz'):
            continue
        meta=p.removesuffix('.data.gz')+'.js.metadata'
        if meta not in files:
            raise ValueError('Falta metadata '+meta)
        files[p.removesuffix('.gz')]=gzip.decompress(files.pop(p))
        parsed=json.loads(files[meta])
        parsed['gzip']=False
        files[meta]=json.dumps(parsed).encode()
    files['VERSION']=b'0.6.1-android1\n'
    return files

def compare(manifest,raw):
    expected={p:info(d) for p,d in webr_expected(raw).items()}
    actual=manifest['files']
    match=sorted(p for p in expected.keys()&actual.keys() if expected[p]==actual[p])
    different=[{'path':p,'expected':expected[p],'apk':actual[p]} for p in sorted(expected.keys()&actual.keys()) if expected[p]!=actual[p]]
    return {'upstream_url':WEBR_URL,'upstream_sha256':sha(raw),'apk_sha256':manifest['apk_sha256'],
            'expected_count':len(expected),'apk_count':len(actual),'identical':match,'different':different,
            'only_upstream_transformed':sorted(expected.keys()-actual.keys()),'only_apk':sorted(actual.keys()-expected.keys())}

def sri_matches(data, sri):
    tokens=sri.split()
    for token in tokens:
        alg,sep,value=token.partition('-')
        if sep and alg in {'sha512','sha384','sha256'} and base64.b64encode(hashlib.new(alg,data).digest()).decode()==value:
            return True
    return False

def notices(files):
    return [{'path':p,**info(d)} for p,d in sorted(files.items()) if any(re.search(r'license|licence|copying|notice|copyright|^ofl(?:\.|$)|patents',part,re.I) for part in pathlib.PurePosixPath(p).parts)]

def npm_collect(lock, output):
    rows=[]
    root=json.loads(lock.read_bytes())['packages']
    archive_dir=output/'npm'
    archive_dir.mkdir(exist_ok=True)
    for path,item in sorted(root.items()):
        if not path or item.get('dev'):
            continue
        name=path.rsplit('node_modules/',1)[-1]
        row={'path':path,'name':name,'version':item['version'],'license_declared':item.get('license'),'url':item.get('resolved'),'integrity':item.get('integrity')}
        try:
            url=row['url'];u=urllib.parse.urlsplit(url)
            if u.scheme!='https' or u.hostname!='registry.npmjs.org':
                raise ValueError('Origen fuera de registry.npmjs.org')
            raw=fetch(url)
            if not sri_matches(raw,row['integrity']):
                raise ValueError('Integridad SRI no coincide')
            files=entries(raw,'package')
            meta=json.loads(files['package.json'])
            if meta['name']!=name or meta['version']!=row['version']:
                raise ValueError('Nombre o versión no coinciden')
            archive=hashlib.sha256(path.encode()).hexdigest()[:24]+'.tgz'
            (archive_dir/archive).write_bytes(raw)
            row.update(status='verified',archive=archive,**info(raw),notice_candidates=notices(files))
        except Exception as e:
            row.update(status='failed',error=str(e))
        rows.append(row)
    return {'lock_sha256':sha(lock.read_bytes()),'runtime_candidates':len(rows),'verified':sum(x['status']=='verified' for x in rows),'rows':rows,
            'limitation':'Archivos de registro candidatos; no prueba inclusión de cada módulo en el bundle ni cobertura completa de avisos.'}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--manifest',type=pathlib.Path,required=True)
    p.add_argument('--lock',type=pathlib.Path,required=True)
    p.add_argument('--output',type=pathlib.Path,required=True)
    p.add_argument('--mode',choices=['webr','npm'],required=True)
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    if a.mode=='webr':
        raw=fetch(WEBR_URL)
        if sha(raw)!=WEBR_SHA256:
            raise SystemExit('Huella de release webR no coincide')
        (a.output/'webr-0.6.1.tar.gz').write_bytes(raw)
        d=compare(json.loads(a.manifest.read_bytes()),raw)
        ok=not any(d[k] for k in ['different','only_upstream_transformed','only_apk'])
        print(f"webR: {len(d['identical'])}/{d['apk_count']} idénticos, {len(d['different'])} distintos")
    else:
        d=npm_collect(a.lock,a.output)
        ok=d['verified']==d['runtime_candidates']
        print(f"npm: {d['verified']}/{d['runtime_candidates']} candidatos verificados")
    (a.output/(a.mode+'.json')).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
    if not ok:
        raise SystemExit(1)

if __name__=='__main__':
    main()
