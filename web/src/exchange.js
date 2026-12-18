// Listado R explícito, sin depender de la estructura interna de FS.lookupPath.
export async function pullExchange(webR, bridge, known, dir, maxBytes) {
  const result = await webR.evalR('list.files("/home/web_user/datos", all.files=TRUE, no..=TRUE, recursive=FALSE, include.dirs=FALSE)');
  let names;
  try { names = await result.toArray(); }
  finally { await webR.destroy(result); }
  for (const name of names) {
    if (typeof name !== 'string' || !name || name === '.' || name === '..' || /[\\/]/.test(name)) continue;
    const bytes = await webR.FS.readFile(dir+'/'+name);
    if (bytes.length > maxBytes) throw new Error('Archivo demasiado grande: '+name);
    let binary='';
    for(let i=0;i<bytes.length;i+=0x8000) binary+=String.fromCharCode(...bytes.subarray(i,i+0x8000));
    const b64=btoa(binary);
    if(known.get(name)===b64) continue;
    const ack=await bridge.writeExchange(name,b64);
    if(!ack?.ok) throw new Error(ack?.error || 'No se guardó '+name);
    known.set(name,b64);
  }
}
