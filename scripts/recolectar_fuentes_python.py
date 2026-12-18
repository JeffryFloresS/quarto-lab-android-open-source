#!/usr/bin/env python3
"""Obtiene sdists PyPI candidatos por versiones del APK, sin ejecutarlos."""
import argparse
import io
import json
import pathlib
import tarfile
import urllib.parse
import urllib.request
import zipfile
from email.parser import BytesParser
from cotejar_fuentes_web import fetch, info

def canon(name):
    import re
    return re.sub(r'[-_.]+','-',name).lower()

def metadata(raw, filename):
    if filename.endswith('.zip'):
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            paths=[p for p in z.namelist() if p.endswith('/PKG-INFO') and not p.endswith('/')]
            if not paths:return None
            p=min(paths,key=lambda x:(x.count('/'),x))
            return BytesParser().parsebytes(z.read(p),headersonly=True)
    with tarfile.open(fileobj=io.BytesIO(raw),mode='r:*') as t:
        choices=[x for x in t if x.isfile() and x.name.endswith('/PKG-INFO')]
        if not choices:return None
        m=min(choices,key=lambda x:(x.name.count('/'),x.name))
        return BytesParser().parsebytes(t.extractfile(m).read(),headersonly=True)

def source_collect(inventory, dest):
    d=json.loads(inventory.read_bytes())
    dest.mkdir(parents=True,exist_ok=True)
    archives=dest/'sdists';archives.mkdir(exist_ok=True)
    results=[];aux=[]
    for item in d['python_distributions']:
        name,version=item['name'],item['version']
        if name.startswith('chaquopy-'):
            aux.append({'name':name,'version':version,'reason':'Requiere receta Chaquopy y fuente/toolchain correspondiente; no se presume PyPI.'})
            continue
        row={'name':name,'version':version}
        try:
            url=f'https://pypi.org/pypi/{urllib.parse.quote(name)}/{urllib.parse.quote(version)}/json'
            j=json.loads(fetch(url))
            if canon(j['info']['name'])!=canon(name) or j['info']['version']!=version:
                raise ValueError('Metadatos PyPI no coinciden')
            choices=sorted((x for x in j['urls'] if x['packagetype']=='sdist'),key=lambda x:(not x['filename'].endswith('.tar.gz'),x['filename']))
            if not choices:raise ValueError('No hay sdist en PyPI')
            a=choices[0]
            parsed=urllib.parse.urlsplit(a['url'])
            if parsed.scheme!='https' or parsed.hostname!='files.pythonhosted.org':
                raise ValueError('Origen no reconocido')
            raw=fetch(a['url'])
            if info(raw)['sha256']!=a['digests']['sha256']:
                raise ValueError('Hash sdist no coincide')
            meta=metadata(raw,a['filename'])
            if meta is None or canon(meta['Name'])!=canon(name) or meta['Version']!=version:
                raise ValueError('PKG-INFO ausente o no coincide')
            out=a['filename']
            if pathlib.PurePosixPath(out).name!=out or '/' in out or '\\' in out:
                raise ValueError('Nombre de archivo inválido')
            (archives/out).write_bytes(raw)
            row.update(status='verified',url=a['url'],filename=a['filename'],archive=out,**info(raw),
                       license_declared=meta['License-Expression'] or (meta['License'] or '')[:2000] or 'NO DECLARADA')
        except Exception as e:
            row.update(status='failed',error=str(e))
        results.append(row)
    result={'apk_sha256':d['apk']['sha256'],'candidates':len(results),'verified':sum(x['status']=='verified' for x in results),'rows':results,'chaquopy_auxiliary':aux,
            'limitation':'Coincidencia de versiones y PKG-INFO no prueba que estas sean las fuentes exactas de los wheels Android, sus parches o toolchain.'}
    (dest/'python.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('inventory',type=pathlib.Path)
    p.add_argument('--output',type=pathlib.Path,required=True)
    a=p.parse_args()
    d=source_collect(a.inventory,a.output)
    print(f"{d['verified']}/{d['candidates']} candidatos PyPI; {len(d['chaquopy_auxiliary'])} auxiliares Chaquopy fuera de PyPI")
    if d['verified']!=d['candidates']:
        raise SystemExit(1)
