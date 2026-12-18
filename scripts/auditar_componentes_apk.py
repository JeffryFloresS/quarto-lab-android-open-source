#!/usr/bin/env python3
"""Inventario estático complementario: .imy, VFS webR, fuentes, META-INF y npm.
No ejecuta ni extrae código, y no acredita por sí solo licencias ni correspondencia.
"""
import argparse
import hashlib
import io
import json
import pathlib
import re
import zipfile
from collections import Counter

def digest(data):
    return hashlib.sha256(data).hexdigest()

def entry(path, data, container):
    return {'container': container, 'path': path, 'bytes': len(data), 'sha256': digest(data)}

def binary_kind(data):
    if data.startswith(b'\x7fELF'):
        return 'ELF'
    if data.startswith(b'\x00asm'):
        return 'Wasm'
    return 'other'

def is_notice(path):
    parts = pathlib.PurePosixPath(path).parts
    return any(k in part.lower() for part in parts for k in ('license', 'licence', 'notice', 'copying', 'copyright'))

def scan(apk, lock):
    lock_data = lock.read_bytes()
    packages = json.loads(lock_data)['packages']
    npm = []
    for p, item in sorted(packages.items()):
        if not p:
            continue
        npm.append({'path': p, 'version': item.get('version'), 'license_declared': item.get('license'),
                    'dev_only': bool(item.get('dev')), 'integrity': item.get('integrity'),
                    'resolved': item.get('resolved')})
    result = {'schema': 1, 'apk_sha256': digest(apk.read_bytes()), 'npm_lock_sha256': digest(lock_data),
              'npm_lock_candidates': npm, 'native_files': [], 'notice_candidates': [],
              'font_files': [], 'android_version_markers': [], 'vfs_images': []}
    def inspect(path, raw, container):
        low = path.lower()
        if low.endswith(('.so','.wasm')) or re.search(r'\.so\.\d',low):
            result['native_files'].append({**entry(path,raw,container),'format':binary_kind(raw)})
        if is_notice(path):
            result['notice_candidates'].append(entry(path,raw,container))
        if low.endswith(('.ttf','.otf','.woff','.woff2')):
            result['font_files'].append(entry(path,raw,container))
    def relevant(path):
        low=path.lower()
        return low.endswith(('.so','.wasm','.ttf','.otf','.woff','.woff2')) or re.search(r'\.so\.\d',low) or is_notice(path)
    with zipfile.ZipFile(apk) as z:
        names=set(z.namelist())
        for path in sorted(names):
            if path.endswith('/'):
                continue
            if relevant(path):
                inspect(path,z.read(path),'APK')
            if path.startswith('META-INF/') and path.endswith('.version'):
                raw=z.read(path)
                value=raw.decode('utf-8').strip()
                result['android_version_markers'].append({**entry(path,raw,'APK'),'value':value,
                      'looks_like_version':bool(re.fullmatch(r'\d+(?:\.\d+)+(?:[-+][\w.-]+)?',value))})
            if path.startswith('assets/chaquopy/') and path.endswith('.imy'):
                with zipfile.ZipFile(io.BytesIO(z.read(path))) as nested:
                    for name in sorted(nested.namelist()):
                        if not name.endswith('/') and relevant(name):
                            inspect(name,nested.read(name),path)
            if path.startswith('assets/web/webr/vfs/') and path.endswith('.js.metadata'):
                meta=json.loads(z.read(path))
                data_path=path.removesuffix('.js.metadata')+'.data'
                if meta.get('gzip') or data_path not in names:
                    raise ValueError('Imagen VFS no reconocida: '+path)
                raw=z.read(data_path)
                result['vfs_images'].append({**entry(data_path,raw,'APK'),'entries':len(meta['files'])})
                for file in meta['files']:
                    name=file['filename']
                    a,b=file['start'],file['end']
                    if not isinstance(a,int) or not isinstance(b,int) or not 0<=a<=b<=len(raw):
                        raise ValueError('Rango VFS inválido: '+name)
                    if relevant(name):
                        inspect(name,raw[a:b],data_path)
    result['summary']={
       'native_by_container':dict(Counter(x['container'] for x in result['native_files'])),
       'native_by_format':dict(Counter(x['format'] for x in result['native_files'])),
       'notice_candidates':len(result['notice_candidates']),
       'fonts':len(result['font_files']),
       'android_markers':len(result['android_version_markers']),
       'android_markers_version_like':sum(x['looks_like_version'] for x in result['android_version_markers']),
       'npm_runtime_candidates':sum(not x['dev_only'] for x in npm),
       'npm_dev_only_candidates':sum(x['dev_only'] for x in npm),
       'vfs_images':len(result['vfs_images'])}
    result['limitations']=[
        'npm: candidatos del lockfile, no prueba de inclusión de cada módulo en el bundle.',
        'META-INF: marcadores de versión visibles, no grafo resuelto completo de dependencias Java.',
        'Archivos de aviso identificados por nombre; no se comprueba texto ni cobertura.',
        'No se resuelven bibliotecas estáticamente enlazadas, paquetes R .tgz ni dependencias transitivas por formato.',
        'No se ejecuta código del APK, no se extraen archivos ni se publica el binario.']
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('apk',type=pathlib.Path)
    p.add_argument('--lock',type=pathlib.Path,default=pathlib.Path('web/package-lock.json'))
    p.add_argument('--output',type=pathlib.Path,required=True)
    args=p.parse_args()
    result=scan(args.apk,args.lock)
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(result['summary'],ensure_ascii=False,indent=2))
