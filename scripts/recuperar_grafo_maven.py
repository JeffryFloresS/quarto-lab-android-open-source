#!/usr/bin/env python3
"""Inventario complementario de una resolución Gradle de la etiqueta original.
Recoge POM y candidatos -sources.jar; no ejecuta los artefactos."""
import argparse, concurrent.futures, json, pathlib, re, urllib.error, xml.etree.ElementTree as ET, zipfile, io
from cotejar_fuentes_web import fetch, info, notices
from recolectar_fuentes_maven import check_pom, verify_hash, GOOGLE, CENTRAL

def parse_graph(text):
    result=set()
    if 'BUILD SUCCESSFUL' not in text or 'FAILED' in text or 'releaseRuntimeClasspath - Runtime classpath' not in text:
        raise ValueError('Resolución incompleta')
    for line in text.splitlines():
        if line.endswith('(c)'):continue
        m=re.search(r'(?:\+---|\\---) ([\w.-]+):([\w.-]+)(?::([^ ]+))?(?: -> ([^ ]+))?',line)
        if m:
            g,a,v,target=m.groups()
            if target and ':' in target:
                raise ValueError('Sustitución de coordenadas no reconocida')
            ver=target or v
            if not ver:raise ValueError('Versión no resuelta')
            result.add((g,a,ver))
    return sorted(result)

def collect_one(c,root):
    g,a,v=c['group'],c['artifact'],c['version']
    repo=GOOGLE if g.startswith('androidx.') else CENTRAL
    key=f'{g}.{a}-{v}'
    base=f"{repo}/{g.replace('.','/')}/{a}/{v}/{a}-{v}"
    row={**c,'pom_url':base+'.pom'}
    try:
        pom=fetch(base+'.pom')
        licenses=check_pom(pom,g,a,v)
        elem=ET.fromstring(pom)
        for x in elem.iter():x.tag=x.tag.rsplit('}',1)[-1]
        packaging=elem.findtext('packaging') or 'jar'
        name=key+'.pom';(root/name).write_bytes(pom)
        row.update(pom_archive=name,pom_sha256=info(pom)['sha256'],declared_licenses=licenses,packaging=packaging)
    except Exception as e:return {**row,'status':'pom_failed','error':str(e)}
    url=base+'-sources.jar'
    try:
        raw=fetch(url);checksum=verify_hash(raw,url)
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            files={p:z.read(p) for p in z.namelist() if not p.endswith('/') and any(k in p.lower() for k in ('license','licence','notice','copying','copyright'))}
            n=len(z.namelist())
        name=key+'-sources.jar';(root/name).write_bytes(raw)
        return {**row,'status':'source_candidate','source_url':url,'source_archive':name,'published_checksum':checksum,'source_entries':n,'notice_candidates':notices(files),**info(raw)}
    except urllib.error.HTTPError as e:
        if e.code==404:return {**row,'status':'no_source_jar','source_url':url,'http_status':404}
        return {**row,'status':'source_failed','error':str(e)}
    except Exception as e:return {**row,'status':'source_failed','error':str(e)}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('graph',type=pathlib.Path)
    p.add_argument('--output',type=pathlib.Path,required=True)
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    g=json.loads(a.graph.read_bytes())
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        rows=list(pool.map(lambda c:collect_one(c,a.output),g['missing_source_candidates']))
    result={'schema':1,'original_commit':g['original_commit'],'graph_sha256':g['graph_sha256'],'rows':rows,
            'source_candidates':sum(r['status']=='source_candidate' for r in rows),
            'no_source_jar':sum(r['status']=='no_source_jar' for r in rows),
            'failures':sum(r['status'].endswith('failed') for r in rows),
            'limitation':'Resolución nueva de la etiqueta, no prueba de grafo histórico ni de incorporación exacta en APK; POM sin fuentes no cierra auditoría.'}
    (a.output/'grafo-fuentes.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
    print({k:result[k] for k in ('source_candidates','no_source_jar','failures')})
    if result['failures']:raise SystemExit(1)
