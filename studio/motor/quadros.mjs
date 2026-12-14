import {bundle} from '@remotion/bundler';
import {renderStill, selectComposition} from '@remotion/renderer';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const AQUI = path.dirname(fileURLToPath(import.meta.url));
const [, , id, pasta, saida, ...tempos] = process.argv;
const serveUrl = await bundle({entryPoint: path.join(AQUI, 'src', 'index.ts'), publicDir: pasta});
const extra = process.env.PROPS ? JSON.parse((await import('node:fs')).readFileSync(process.env.PROPS, 'utf8')) : {};
const inputProps = {...extra, semAudio: true};
const composition = await selectComposition({serveUrl, id, inputProps});
for (const s of tempos) {
  await renderStill({composition, serveUrl, frame: Math.round(parseFloat(s) * 30), output: path.join(saida, `f${s}.jpg`), imageFormat: 'jpeg', scale: .3, inputProps, chromiumOptions: {gl: 'angle'}});
}
console.log('ok');
