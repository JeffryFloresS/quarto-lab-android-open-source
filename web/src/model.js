// Modelo interno del cuaderno, independiente del formato (.qmd / .ipynb).
let counter = 0;
export const newId = () => `c${Date.now().toString(36)}${(counter++).toString(36)}`;

/** @typedef {{type:'stream'|'text'|'html'|'image'|'error', text?:string, html?:string, png?:string, name?:string}} Output */
/** @typedef {{id:string, kind:'markdown'|'code', engine:'python'|'r'|null, source:string, outputs:Output[], options?:string}} Cell */

export function makeCell(kind, engine = null, source = '') {
  return { id: newId(), kind, engine: kind === 'code' ? (engine || 'python') : null, source, outputs: [] };
}

export function emptyNotebook(title = 'Sin título') {
  return {
    meta: { title, format: 'html', 'jupyter': undefined },
    frontMatter: `title: "${title}"\nformat: html`,
    cells: [
      makeCell('markdown', null, `# ${title}\n\nEscribe Markdown y fórmulas como $\\bar{x} = \\frac{1}{n}\\sum x_i$.`),
      makeCell('code', 'python', 'import numpy as np\nnp.random.seed(2026)\nx = np.random.normal(50, 10, 100)\nx.mean(), x.std(ddof=1)'),
      makeCell('code', 'r', 'set.seed(2026)\ny <- rnorm(100, 50, 10)\nsummary(y)'),
    ],
  };
}
