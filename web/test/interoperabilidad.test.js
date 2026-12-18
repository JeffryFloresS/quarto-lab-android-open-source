import { test } from 'node:test';
import assert from 'node:assert/strict';
import { parseIpynb, serializeIpynb } from '../src/ipynb.js';

const notebook = (language, source, name = language) => JSON.stringify({
  nbformat: 4, nbformat_minor: 5,
  metadata: { kernelspec: { language, name, display_name: language } },
  cells: [{ id: 'a', cell_type: 'code', metadata: {}, source: [source], outputs: [], execution_count: null }]
});

test('portal native R notebook stays R and exports without Python magic', () => {
  const nb = parseIpynb(notebook('R', 'mean(c(1,2,3))', 'ir'));
  assert.equal(nb.cells[0].engine, 'r');
  const exported = JSON.parse(serializeIpynb(nb));
  assert.equal(exported.metadata.kernelspec.name, 'ir');
  assert.equal(exported.cells[0].source.join(''), 'mean(c(1,2,3))');
  assert.ok(exported.cells[0].id);
  assert.equal(parseIpynb(JSON.stringify(exported)).cells[0].engine, 'r');
});

test('unsupported MATLAB stays non-executable Markdown', () => {
  const nb = parseIpynb(notebook('matlab', 'mean([1 2 3])'));
  assert.equal(nb.cells[0].kind, 'markdown');
  assert.ok(nb.cells[0].source.includes('mean([1 2 3])'));
});

test('ordinary Python stays Python', () => {
  assert.equal(parseIpynb(notebook('python', 'print(1)', 'python3')).cells[0].engine, 'python');
});
