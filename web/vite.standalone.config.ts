import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { defineConfig } from 'vite';
import { viteSingleFile } from 'vite-plugin-singlefile';

const web = fileURLToPath(new URL('.', import.meta.url));
const text = (path: string) => readFileSync(resolve(web, path), 'utf8');
const data = (path: string, type: string) => `data:${type};base64,${readFileSync(resolve(web, path)).toString('base64')}`;
const dependencies = ['fflate', 'mediabunny', 'ml-matrix', 'is-any-array', 'ml-array-rescale', 'ml-array-max', 'ml-array-min'];
const notices = [
  'Clingframe standalone studio\nThis file includes the application, actual cloth, paper and garment surface projects, and original design artwork. Models are downloaded separately for authoring. Complete application and runtime licenses are embedded in this HTML and available through Licenses > Save license notices. Source credit for the garment footage is available in its project and exported video.',
  text('../LICENSE'),
  `Source-distribution record\nThe following repository and HTTP distribution paths identify those published source and server builds. All runtime license texts for this standalone file are included further below.\n\n${text('../THIRD_PARTY.md')}`,
  ...dependencies.map(name => {
    const metadata = JSON.parse(text(`node_modules/${name}/package.json`)) as { version: string };
    return `${name} ${metadata.version}\n\n${text(`node_modules/${name}/LICENSE`)}`;
  }),
].join('\n\n');

export default defineConfig({
  base: './',
  publicDir: false,
  define: { __CLINGFRAME_DISTRIBUTION__: JSON.stringify({
    assets: {
      cloth: data('public/examples/cloth.clingframe', 'application/zip'),
      paper: data('public/examples/paper.clingframe', 'application/zip'),
      garment: data('public/examples/garment.clingframe', 'application/zip'),
      design: data('public/examples/design.png', 'image/png'),
    },
    notices,
  }) },
  plugins: [viteSingleFile({ removeViteModuleLoader: true, outputFileName: 'Clingframe.html' })],
  build: { outDir: '../.cache/standalone', emptyOutDir: false },
});
