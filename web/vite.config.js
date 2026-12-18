import { defineConfig } from 'vite';
// El bundle se genera dentro de los assets de Android: se sirve en
// https://appassets.androidplatform.net/app/ (sin red) mediante WebViewAssetLoader.
export default defineConfig({
  base: './',
  build: { outDir: '../app/src/main/assets/web/app', emptyOutDir: true, target: 'es2020', sourcemap: false, chunkSizeWarningLimit: 2000 },
  server: { fs: { allow: ['..'] } },
});
