// Uso: node render.mjs <props.json> <pasta com assets/> <saida.mp4>
import {bundle} from '@remotion/bundler';
import {renderMedia, selectComposition} from '@remotion/renderer';
import path from 'node:path';
import fs from 'node:fs';
import os from 'node:os';
import {fileURLToPath} from 'node:url';
const AQUI = path.dirname(fileURLToPath(import.meta.url));
const [, , propsPath, pasta, saida, comp = 'Estudio'] = process.argv;
const inputProps = JSON.parse(fs.readFileSync(propsPath, 'utf8'));
const serveUrl = await bundle({entryPoint: path.join(AQUI, 'src', 'index.ts'), publicDir: pasta});
const composition = await selectComposition({serveUrl, id: comp, inputProps});
let ultimo = -1;
const temp = path.join(pasta, 'video-em-montagem.mp4');
await renderMedia({composition, serveUrl, codec: 'h264', crf: 18, outputLocation: temp, inputProps,
  concurrency: Math.max(1, Math.min(3, os.cpus().length - 1)), chromiumOptions: {gl: 'angle'},
  onProgress: ({progress}) => { const p = Math.floor(progress * 10); if (p !== ultimo) { ultimo = p; console.log(`render ${p * 10}%`); } }});
// se o vídeo antigo estiver aberto no reprodutor, o Windows não deixa substituir: salva com outro nome
let final = saida;
try { fs.copyFileSync(temp, saida); } catch (e) {
  const h = new Date(); const marca = `${String(h.getHours()).padStart(2, '0')}h${String(h.getMinutes()).padStart(2, '0')}`;
  final = saida.replace(/\.mp4$/i, ` (novo ${marca}).mp4`);
  fs.copyFileSync(temp, final);
  console.log('AVISO: o vídeo antigo estava aberto; o novo foi salvo como ' + path.basename(final));
}
fs.rmSync(temp, {force: true});
console.log('OK ' + final);
