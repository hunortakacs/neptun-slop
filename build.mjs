// Builds dist/chrome and dist/firefox from one source: Dark Reader and both stylesheets are inlined into content.js.
import { cpSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';

const pkg = JSON.parse(readFileSync('package.json', 'utf8'));
const base = JSON.parse(readFileSync('manifest.json', 'utf8'));
const read = (path) => readFileSync(path, 'utf8');

const content = [
  read('node_modules/darkreader/darkreader.js'),
  `const SLOPSTRAP_CSS = ${JSON.stringify(read('vendor/slopstrap.css'))};`,
  `const SKIN_CSS = ${JSON.stringify(read('src/skin.css'))};`,
  read('src/content.js'),
].join('\n');

const targets = {
  chrome: { minimum_chrome_version: '111' },
  firefox: {
    browser_specific_settings: {
      gecko: {
        id: '{9e4faed8-e352-4f22-92a6-1b159ea749b0}',
        strict_min_version: '128.0',
        data_collection_permissions: { required: ['none'] },
      },
    },
  },
};

rmSync('dist', { recursive: true, force: true });
for (const [name, extra] of Object.entries(targets)) {
  const out = `dist/${name}`;
  mkdirSync(out, { recursive: true });
  writeFileSync(`${out}/manifest.json`, JSON.stringify({ ...base, version: pkg.version, ...extra }, null, 2) + '\n');
  writeFileSync(`${out}/content.js`, content);
  cpSync('icons', `${out}/icons`, { recursive: true });
}
console.log(`built ${pkg.version} for ${Object.keys(targets).join(', ')}`);
