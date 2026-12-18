#!/usr/bin/env python3
"""Inventario reproducible de dependencias del APK (sin ejecutar su código).
Los metadatos no prueban por sí solos el cumplimiento de licencias.
"""
import argparse
import hashlib
import io
import json
import pathlib
import zipfile
from email.parser import BytesParser


def digest(data, algorithm='sha256'):
    return hashlib.new(algorithm, data).hexdigest()


def dcf(text):
    records = []
    row, key = {}, None
    for line in text.splitlines() + ['']:
        if not line.strip():
            if row:
                records.append(row)
                row, key = {}, None
        elif line[0].isspace() and key:
            row[key] += ' ' + line.strip()
        elif ':' in line:
            key, value = line.split(':', 1)
            row[key] = value.strip()
    return records


def inventory(apk):
    apk = pathlib.Path(apk)
    result = {'schema': 1, 'apk': {'name': apk.name, 'sha256': digest(apk.read_bytes()), 'size_bytes': apk.stat().st_size},
              'r_packages': [], 'python_distributions': [], 'native_libraries': [], 'license_files': [], 'font_files': []}
    with zipfile.ZipFile(apk) as z:
        names = set(z.namelist())
        p = next(n for n in names if n.startswith('assets/web/webr-repo/') and n.endswith('/PACKAGES'))
        result['webr'] = {'version': z.read('assets/web/webr/VERSION').decode().strip(),
                          'wasm_sha256': digest(z.read('assets/web/webr/R.wasm'))}
        indexed = set()
        for row in dcf(z.read(p).decode()):
            filename = row.get('File', f"{row['Package']}_{row['Version']}.tgz")
            if '/' in filename or '\\' in filename or filename in indexed:
                raise ValueError(f'Archivo R inválido: {filename}')
            indexed.add(filename)
            payload = z.read(p.rsplit('/', 1)[0] + '/' + filename)
            if row.get('MD5sum') and digest(payload, 'md5') != row['MD5sum']:
                raise ValueError(f'Checksum R no coincide: {filename}')
            result['r_packages'].append({'name': row['Package'], 'version': row['Version'], 'license_declared': row.get('License', 'NO DECLARADA'), 'archive': filename, 'sha256': digest(payload), 'size_bytes': len(payload), 'index_md5_verified': bool(row.get('MD5sum'))})
        packaged = {n.rsplit('/', 1)[-1] for n in names if n.startswith(p.rsplit('/',1)[0]+'/') and n.endswith('.tgz')}
        if indexed != packaged:
            raise ValueError('No coinciden paquetes R empaquetados e índice')
        for n in sorted(names):
            low = n.lower()
            if low.endswith('.so'):
                result['native_libraries'].append({'path': n, 'sha256': digest(z.read(n))})
            if low.endswith(('.ttf','.woff','.woff2','.otf')):
                result['font_files'].append(n)
            if any(x in pathlib.PurePosixPath(low).name for x in ('license','licence','notice','copying','copyright')) and not n.endswith('/'):
                result['license_files'].append(n)
            if n.startswith('assets/chaquopy/requirements-') and n.endswith('.imy'):
                with zipfile.ZipFile(io.BytesIO(z.read(n))) as nested:
                    for m in sorted(nested.namelist()):
                        if m.endswith('.dist-info/METADATA'):
                            msg = BytesParser().parsebytes(nested.read(m), headersonly=True)
                            prefix = m.rsplit('/',1)[0]+'/'
                            result['python_distributions'].append({'name': msg['Name'], 'version': msg['Version'], 'license_declared': msg['License-Expression'] or (msg['License'] or '')[:2000] or 'NO DECLARADA', 'license_classifiers': [x for x in msg.get_all('Classifier',[]) if x.startswith('License ::')], 'archive': n, 'license_files': [f for f in nested.namelist() if f.startswith(prefix) and not f.endswith('/') and any(k in f.lower() for k in ('license','licence','copying','notice'))]})
        result['r_packages'].sort(key=lambda x:x['name'].lower())
        result['python_distributions'].sort(key=lambda x:x['name'].lower())
        result['limitations'] = ['No acredita licencias de Java/Android, npm ni dependencias transitivas enlazadas en binarios nativos o WASM.', 'Los campos License son declaraciones de metadatos; verificar textos, fuentes correspondientes y obligaciones.', 'No se inspeccionan datos de usuarios ni credenciales. No se distribuye el APK ni se ejecuta código del APK.']
    return result


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('apk', type=pathlib.Path)
    cli.add_argument('--output', type=pathlib.Path, required=True)
    args = cli.parse_args()
    data = inventory(args.apk)
    args.output.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(f"{len(data['r_packages'])} paquetes R; {len(data['python_distributions'])} distribuciones Python; {len(data['native_libraries'])} bibliotecas nativas; {len(data['font_files'])} fuentes con extensión conocida")
