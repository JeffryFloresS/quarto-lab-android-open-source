import { test } from 'node:test';
import assert from 'node:assert/strict';
import { parseQmd, serializeQmd } from '../src/qmd.js';
import { parseIpynb, serializeIpynb } from '../src/ipynb.js';

const QMD = `---
title: "Prueba"
format: html
---

# Hola

Texto con $x^2$.

\`\`\`{python}
#| echo: false
import numpy as np
np.mean([1,2,3])
\`\`\`

Entre medio.

\`\`\`{r label="a"}
summary(c(1,2,3))
\`\`\`
`;

test('qmd ida y vuelta', () => {
  const nb = parseQmd(QMD);
  assert.equal(nb.meta.title, 'Prueba');
  assert.deepEqual(nb.cells.map((c) => c.engine || c.kind), ['markdown', 'python', 'markdown', 'r']);
  assert.equal(nb.cells[3].options, 'label="a"');
  assert.equal(serializeQmd(nb), QMD);
});

test('ipynb ida y vuelta con celdas R', () => {
  const nb = parseQmd(QMD);
  nb.cells[1].outputs = [{ type: 'text', text: '2.0' }];
  const back = parseIpynb(serializeIpynb(nb));
  assert.deepEqual(back.cells.map((c) => c.engine || c.kind), ['markdown', 'python', 'markdown', 'r']);
  assert.equal(back.cells[3].source, 'summary(c(1,2,3))');
  assert.equal(back.cells[1].outputs[0].text, '2.0');
});

test('qmd: bloques ``` literales en Markdown no se parten', async () => {
  const { parseQmd } = await import('../src/qmd.js');
  const t = '````\n```{python}\nprint(1)\n```\n````\n\ntexto\n\n```{r}\nx <- 1\n```\n';
  const nb = parseQmd(t);
  assert.equal(nb.cells.length, 2);
  assert.equal(nb.cells[0].kind, 'markdown');
  assert.ok(nb.cells[0].source.includes('```{python}'));
  assert.equal(nb.cells[1].engine, 'r');
});

test('ipynb de Colab: celdas markdown con bloques y adjuntos', async () => {
  const { parseIpynb } = await import('../src/ipynb.js');
  const { serializeQmd, parseQmd } = await import('../src/qmd.js');
  const nb = parseIpynb(JSON.stringify({ cells: [
    { cell_type: 'markdown', metadata: { id: 'x' }, source: ['## T\n', '```python\n', 'print("a")\n', '```\n', '![i](attachment:a.png)'], attachments: { 'a.png': { 'image/png': 'AAAA' } } },
    { cell_type: 'code', metadata: {}, source: ['%%R\n', 'x <- 1'], outputs: [], execution_count: null },
  ], metadata: {}, nbformat: 4, nbformat_minor: 0 }));
  assert.ok(nb.cells[0].source.includes('data:image/png;base64,AAAA'));
  const back = parseQmd(serializeQmd(nb));
  assert.equal(back.cells.length, 2);
  assert.equal(back.cells[1].engine, 'r');
});
