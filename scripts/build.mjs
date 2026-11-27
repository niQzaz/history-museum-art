import { cp, rm, mkdir, writeFile, readFile, access } from 'node:fs/promises';
import { resolve } from 'node:path';

// One full exhibition build for local preview and GitHub Pages.
const content = JSON.parse(await readFile('public/data/content.json', 'utf8'));
for (const item of content.items) {
  await access(resolve('public', item.image));
  await access(resolve('public', item.sceneImage));
}
await rm('dist', { recursive: true, force: true });
await mkdir('dist', { recursive: true });
await cp('public', 'dist', { recursive: true });
await cp('src', 'dist/src', { recursive: true });
await cp('index.html', 'dist/index.html');
// Legacy UI flag: true enables original reproductions and full panels.
await writeFile('dist/data/mode.json', JSON.stringify({ local: true }));
console.log('Built', resolve('dist'), '(full exhibition)');
