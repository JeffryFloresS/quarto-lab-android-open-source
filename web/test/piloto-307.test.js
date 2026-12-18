import {test} from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {parseQmd,serializeQmd} from '../src/qmd.js';
import {parseIpynb,serializeIpynb} from '../src/ipynb.js';
const source=fs.readFileSync(new URL('../../app/src/main/assets/examples/prueba-integrada-307.qmd',import.meta.url),'utf8');
test('cuaderno integrado mantiene motores y código en ambos formatos',()=>{
 const nb=parseQmd(source);
 const code=n=>n.cells.filter(c=>c.kind==='code').map(c=>[c.engine,c.source]);
 assert.deepEqual(code(nb).map(x=>x[0]),['python','r','python','r']);
 assert.deepEqual(code(parseQmd(serializeQmd(nb))),code(nb));
 assert.deepEqual(code(parseIpynb(serializeIpynb(nb))),code(nb));
});
