#!/usr/bin/env python3
"""Inspección estática ELF de APK; requiere GNU readelf. No carga las bibliotecas."""
import argparse, collections, hashlib, io, json, os, pathlib, re, subprocess, tempfile, zipfile

def digest(data):
    return hashlib.sha256(data).hexdigest()

def android_note(text):
    # GNU readelf muestra los bytes de NT_VERSION de Android.
    section=re.search(r'Android\s+0x[0-9a-f]+\s+NT_VERSION[^\n]*?\s+description data:\s*([0-9a-fA-F ]+)',text)
    if not section:return None
    data=bytes.fromhex(section[1])
    if len(data)<132:return None
    return {'api_level':int.from_bytes(data[:4],'little'),
            'ndk_revision':data[4:68].split(b'\0')[0].decode('ascii',errors='replace'),
            'ndk_build':data[68:132].split(b'\0')[0].decode('ascii',errors='replace')}

def inspect(raw):
    with tempfile.NamedTemporaryFile() as f:
        f.write(raw);f.flush()
        output=subprocess.run(['readelf','-W','-h','-d','-n',f.name],check=True,
                              stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env={**os.environ,'LC_ALL':'C'}).stdout
    match=lambda p: (m[1].strip() if (m:=re.search(p,output,re.M)) else None)
    return {'machine':match(r'^\s*Machine:\s*(.+)$'),'elf_class':match(r'^\s*Class:\s*(.+)$'),
            'soname':match(r'\(SONAME\).*?\[([^\]]+)\]'),'needed':re.findall(r'\(NEEDED\).*?\[([^\]]+)\]',output),
            'build_id':match(r'Build ID:\s*([a-f0-9]+)'), 'android_note':android_note(output)}

def scan(apk, inventory):
    source=json.loads(inventory.read_bytes())
    if digest(apk.read_bytes())!=source['apk_sha256']:raise ValueError('APK no coincide')
    records=[];version_markers={}
    nested={}
    with zipfile.ZipFile(apk) as z:
        try:
            for x in source['native_files']:
                if x['format']!='ELF':continue
                p=x['path']; c=x['container']
                if c=='APK':raw=z.read(p)
                else:
                    if not c.endswith('.imy'):raise ValueError('Contenedor ELF inesperado')
                    if c not in nested:nested[c]=zipfile.ZipFile(io.BytesIO(z.read(c)))
                    raw=nested[c].read(p)
                if digest(raw)!=x['sha256']:raise ValueError('Hash ELF no coincide')
                data=inspect(raw)
                records.append({**x,**data})
                # Solo cadenas de versión dirigidas, no exportar otras cadenas del binario.
                if p.endswith('/libpython3.10.so'):
                    version_markers['CPython']=sorted(set(v.decode() for v in re.findall(rb'(?<![0-9.])3\.10\.\d+\x00',raw)))
                    version_markers['CPython']=[v.rstrip('\0') for v in version_markers['CPython']]
                if p.endswith('/libcrypto_python.so'):
                    version_markers['OpenSSL']=sorted(set(v.decode() for v in re.findall(rb'OpenSSL [0-9][ -~]{0,80}',raw)))
                if p.endswith('/libsqlite3_python.so'):
                    version_markers['SQLite']=sorted(set(v.decode().rstrip('\0') for v in re.findall(rb'3\.\d{1,2}\.\d{1,2}\x00',raw)))
        finally:
            for f in nested.values():f.close()
    names=collections.defaultdict(list)
    for x in records:
        name=pathlib.PurePosixPath(x['path']).name
        for k in {name,x['soname']}-{None}:
            names[k].append({'container':x['container'],'path':x['path']})
    needed=collections.Counter(n for x in records for n in x['needed'])
    return {'schema':1,'apk_sha256':source['apk_sha256'],'elf_count':len(records),
            'architecture_counts':dict(collections.Counter(x['machine'] for x in records)),
            'ndk_note_counts':dict(collections.Counter((x['android_note'] or {}).get('ndk_revision','sin nota') for x in records)),
            'version_string_candidates':version_markers,
            'needed_packaged_candidates':{n:{'references':needed[n],'providers':names[n]} for n in sorted(needed) if n in names},
            'needed_without_packaged_provider':{n:needed[n] for n in sorted(needed) if n not in names},
            'records':records,'limitations':['DT_NEEDED y SONAME no prueban la resolución efectiva en tiempo de ejecución; no incluyen carga dinámica ni enlace estático.',
            'Notas NDK y cadenas de versión son evidencia del binario, no certificación de fuentes correspondientes.',
            'Wasm, código Java y paquetes R no están incluidos en este análisis ELF.']}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('apk',type=pathlib.Path)
    p.add_argument('--inventory',type=pathlib.Path,required=True)
    p.add_argument('--output',type=pathlib.Path,required=True)
    a=p.parse_args();d=scan(a.apk,a.inventory)
    a.output.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in d.items() if k not in {'records','needed_packaged_candidates'}},ensure_ascii=False,indent=2))
