// Runtime test with an HTTP server bound only to loopback, serving pinned archives.
import { WebR } from "webr";
import http from "node:http";
import { readFile } from "node:fs/promises";
import path from "node:path";
const repo=path.resolve(process.argv[2] || "repo");
const server=http.createServer(async (req,res)=>{
  try {
    const file=path.join(repo,new URL(req.url,"http://localhost").pathname);
    if (!file.startsWith(repo+path.sep)) throw Error("Ruta inválida");
    const bytes=await readFile(file);
    res.writeHead(200,{"Content-Type":file.endsWith(".tgz")?"application/gzip":"text/plain"});
    res.end(bytes);
  } catch {res.writeHead(404);res.end();}
});
await new Promise(resolve=>server.listen(0,"127.0.0.1",resolve));
const url="http://127.0.0.1:"+server.address().port;
async function test() {
  const w=new WebR({repoUrl:url,interactive:false});
  try {
    await w.init();
    await w.evalRVoid('options(repos=c(QLAB="'+url+'"), webr_pkg_repos="'+url+'"); webr::shim_install()');
    await w.evalRVoid('library(moments); library(nortest); library(pracma); stopifnot(getRversion() == "4.6.0", abs(moments::skewness(c(1,2,3))) < 1e-10, is.finite(nortest::ad.test(c(-2,-1,0,0.2,1,2,3,4))$p.value), abs(pracma::trapz(0:2,c(0,1,2))-2)<1e-10)');
    console.log("PASS webR",await w.evalRString('R.version.string'));
  } finally {await w.close();}
}
try {
  await test();
  // Nuevo motor: vuelve a instalar desde los mismos archivos locales.
  await test();
} finally {server.close();}
