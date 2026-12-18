#!/usr/bin/env python3
"""Candidatos Maven por marcadores APK. No ejecuta Gradle ni artefactos."""
import argparse, concurrent.futures, hashlib, io, json, pathlib, urllib.error, xml.etree.ElementTree as ET, zipfile
from cotejar_fuentes_web import fetch, info, notices
GOOGLE='https://dl.google.com/dl/android/maven2'
CENTRAL='https://repo.maven.apache.org/maven2'

def coordinates(marker):
    key=pathlib.PurePosixPath(marker['path']).name.removesuffix('.version')
    if not marker['looks_like_version']:return None
    version=marker['value']
    if key.startswith('androidx.'):
        g,a=key.split('_',1)
        # Los marcadores no distinguen variantes KMP/Android.
        variants=[a+'-android',a] if g.startswith(('androidx.compose.','androidx.lifecycle','androidx.navigation')) else [a]
        return GOOGLE,g,variants,version
    if key=='kotlinx_coroutines_core':return CENTRAL,'org.jetbrains.kotlinx',['kotlinx-coroutines-core-jvm','kotlinx-coroutines-core'],version
    if key=='kotlinx_coroutines_android':return CENTRAL,'org.jetbrains.kotlinx',['kotlinx-coroutines-android'],version
    return None

def verify_hash(raw,url):
    for alg in ['sha256','sha1']:
        try:
            value=fetch(url+'.'+alg).decode().split()[0].lower()
        except (urllib.error.URLError,UnicodeError,IndexError):
            continue
        if hashlib.new(alg,raw).hexdigest()!=value:raise ValueError('Checksum publicado no coincide')
        return {alg:value}
    return None

def check_pom(raw,g,a,v):
    root=ET.fromstring(raw)
    for x in root.iter():x.tag=x.tag.rsplit('}',1)[-1]
    parent=root.find('parent')
    group=root.findtext('groupId') or (parent.findtext('groupId') if parent is not None else None)
    version=root.findtext('version') or (parent.findtext('version') if parent is not None else None)
    if (group,root.findtext('artifactId'),version)!=(g,a,v):
        raise ValueError('Coordenadas POM no coinciden')
    return [{'name':x.findtext('name'),'url':x.findtext('url')} for x in root.findall('licenses/license')]

def one(marker,output):
    row={'marker':marker['path'],'marker_version':marker['value'],'attempts':[]}
    c=coordinates(marker)
    if c is None:return {**row,'status':'unresolved_marker'}
    repo,group,variants,version=c
    for a in variants:
        base=f"{repo}/{group.replace('.','/')}/{a}/{version}/{a}-{version}"
        try:
            pom=fetch(base+'.pom');licenses=check_pom(pom,group,a,version)
            url=base+'-sources.jar';raw=fetch(url)
            checksum=verify_hash(raw,url)
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                files={p:z.read(p) for p in z.namelist() if not p.endswith('/') and any(k in p.lower() for k in ('license','licence','notice','copying','copyright'))}
                n=len(z.namelist())
            key=group+'.'+a+'-'+version
            (output/(key+'-sources.jar')).write_bytes(raw)
            (output/(key+'.pom')).write_bytes(pom)
            return {**row,'status':'source_candidate','group':group,'artifact':a,'version':version,
                    'source_url':url,'pom_url':base+'.pom','source_archive':key+'-sources.jar',
                    'pom_archive':key+'.pom','pom_sha256':info(pom)['sha256'],'declared_licenses':licenses,
                    'published_checksum':checksum,'source_entries':n,'notice_candidates':notices(files),**info(raw)}
        except Exception as e:row['attempts'].append({'artifact':a,'error':str(e)})
    return {**row,'status':'failed'}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('inventory',type=pathlib.Path)
    p.add_argument('--output',type=pathlib.Path,required=True)
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    root=json.loads(a.inventory.read_bytes())
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        rows=list(pool.map(lambda m:one(m,a.output),root['android_version_markers']))
    d={'schema':1,'apk_sha256':root['apk_sha256'],'marker_count':len(rows),'source_candidates':sum(x['status']=='source_candidate' for x in rows),
       'rows':rows,'limitation':'Coordenadas candidatas inferidas de marcadores; las variantes no prueban inclusión exacta ni constituyen un grafo Maven resuelto. Los jars fuente no garantizan fuentes de todo el código empaquetado.'}
    (a.output/'maven.json').write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n')
    print(f"{d['source_candidates']}/{d['marker_count']} marcadores con candidatos, {sum(x['status']=='unresolved_marker' for x in rows)} marcadores sin coordenada")
    if any(x['status']=='failed' for x in rows):raise SystemExit(1)
