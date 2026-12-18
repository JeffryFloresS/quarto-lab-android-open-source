#!/usr/bin/env python3
"""Recuperación estática de candidatos fuente por receta o marcador binario.
No compila, ejecuta ni extrae archivos al sistema.
"""
import argparse, hashlib, io, json, pathlib, re, tarfile, zipfile
from cotejar_fuentes_web import fetch, info

# Rutas oficiales o espejos del proyecto; la concordancia de versión no
# establece correspondencia con los parches de Chaquopy.
SOURCES={
 'freetype':('2.9.1',['https://download.savannah.gnu.org/releases/freetype/freetype-2.9.1.tar.gz','https://download-mirror.savannah.gnu.org/releases/freetype/freetype-2.9.1.tar.gz'],r'freetype-2\.9\.1'),
 'libjpeg-turbo':('1.5.3',['https://downloads.sourceforge.net/project/libjpeg-turbo/1.5.3/libjpeg-turbo-1.5.3.tar.gz','https://github.com/libjpeg-turbo/libjpeg-turbo/archive/refs/tags/1.5.3.tar.gz'],r'libjpeg-turbo-1\.5\.3'),
 'libpng':('1.6.34',['https://github.com/glennrp/libpng/archive/refs/tags/v1.6.34.tar.gz','https://download.sourceforge.net/libpng/libpng-1.6.34.tar.gz'],r'libpng-1\.6\.34'),
 'OpenBLAS':('0.2.20',['https://github.com/xianyi/OpenBLAS/archive/v0.2.20.tar.gz'],r'OpenBLAS-0\.2\.20'),
 'CPython':('3.10.22',['https://www.python.org/ftp/python/3.10.22/Python-3.10.22.tgz'],r'Python-3\.10\.22'),
 'OpenSSL':('3.5.9',['https://github.com/openssl/openssl/releases/download/openssl-3.5.9/openssl-3.5.9.tar.gz','https://github.com/openssl/openssl/archive/refs/tags/openssl-3.5.9.tar.gz'],r'openssl-(?:openssl-)?3\.5\.9'),
 'SQLite':('3.53.4',['https://www.sqlite.org/2026/sqlite-src-3530400.zip'],r'sqlite-src-3530400')
}

def archive_index(raw):
    if raw.startswith(b'PK\x03\x04'):
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            members=[n for n in z.namelist() if not n.endswith('/')]
            return archive_details(members,z.read,'.zip')
    with tarfile.open(fileobj=io.BytesIO(raw),mode='r:*') as t:
        members=[m.name for m in t if m.isfile()]
        return archive_details(members,lambda p:t.extractfile(p).read(),'.tar.gz')

def archive_details(members,read,suffix):
    roots=sorted({p.removeprefix('./').split('/')[0] for p in members})
    notices=[]
    for p in members:
        name=pathlib.PurePosixPath(p).name.lower()
        if re.match(r'^(licen[cs]e|copying|copyright|notice|ftl)([._-].*|$)',name):
            x=read(p);notices.append({'path':p,**info(x)})
    return {'roots':roots,'members':len(members),'notice_candidates':notices,'suffix':suffix}

def collect(output):
    output.mkdir(parents=True,exist_ok=True)
    rows=[]
    for name,(version,urls,pattern) in SOURCES.items():
        row={'name':name,'version':version,'attempts':[]}
        for url in urls:
            try:
                raw=fetch(url)
                index=archive_index(raw)
                if not any(re.fullmatch(pattern,r,re.I) for r in index['roots']):
                    raise ValueError('Raíz de archivo no coincide')
                filename=f'{name}-{version}'+index.pop('suffix')
                (output/filename).write_bytes(raw)
                row.update(status='verified_candidate',url=url,archive=filename,**info(raw),**index)
                break
            except Exception as e:row['attempts'].append({'url':url,'error':str(e)})
        else:row['status']='failed'
        rows.append(row)
    result={'schema':1,'verified_candidates':sum(x['status']=='verified_candidate' for x in rows),'total':len(rows),'rows':rows,
            'pending_toolchain':['libc++_shared: NDK r27-beta1 11883388','libgfortran: NDK r18b 5063045; GCC 4.9'],
            'limitation':'Coincidencia de nombre y versión del archivo fuente candidato; no acredita parches, revisión de wheel o toolchain exactos.'}
    (output/'nativas.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
    print(f"{result['verified_candidates']}/{result['total']} candidatos fuente")
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=pathlib.Path,required=True)
    a=p.parse_args();d=collect(a.output)
    if d['verified_candidates']!=d['total']:raise SystemExit(1)
