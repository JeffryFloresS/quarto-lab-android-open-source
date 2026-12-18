import {test} from 'node:test';
import assert from 'node:assert/strict';
import {pullExchange} from '../src/exchange.js';
function fake(){
 const writes=[];
 const webR={evalR:async()=>({toArray:async()=>['prueba_307_r.csv'],}),destroy:async(obj)=>{assert.equal(typeof obj.toArray,'function')},FS:{readFile:async()=>new TextEncoder().encode('z\n-1\n0\n1\n')}};
 const bridge={writeExchange:async(n,b)=>{writes.push([n,b]);return {ok:true}}};
 return {webR,bridge,writes};
}
test('R a Android: listado R y contenido CSV',async()=>{
 const {webR,bridge,writes}=fake();const known=new Map();
 await pullExchange(webR,bridge,known,'/home/web_user/datos',100);
 assert.equal(writes[0][0],'prueba_307_r.csv');
 assert.equal(atob(writes[0][1]),'z\n-1\n0\n1\n');
 await pullExchange(webR,bridge,known,'/home/web_user/datos',100);
 assert.equal(writes.length,1);
});
test('error de escritura no marca archivo como sincronizado',async()=>{
 const {webR,bridge}=fake();const known=new Map();
 bridge.writeExchange=async()=>({error:'fallo'});
 await assert.rejects(pullExchange(webR,bridge,known,'/home/web_user/datos',100),/fallo/);
 assert.equal(known.size,0);
});
