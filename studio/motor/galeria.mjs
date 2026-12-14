// Gera as prévias da Galeria de Efeitos (3 s, em repetição) em app/galeria/<id>.mp4
// Uso: node galeria.mjs [id1 id2 ...]   (sem ids: todos os que ainda não têm prévia)
import {bundle} from '@remotion/bundler';
import {renderMedia, selectComposition} from '@remotion/renderer';
import path from 'node:path';
import fs from 'node:fs';
import {fileURLToPath} from 'node:url';
import {execFileSync} from 'node:child_process';
const AQUI = path.dirname(fileURLToPath(import.meta.url));
const BASE = path.dirname(AQUI);
const OUT = process.env.SAIDA || path.join(BASE, 'app', 'galeria');
fs.mkdirSync(OUT, {recursive: true});
const AMOSTRA = process.env.AMOSTRA || path.join(BASE, 'producao', 'AMOSTRA');   // pasta com props.json + assets/ de exemplo
const base = JSON.parse(fs.readFileSync(path.join(AMOSTRA, 'props.json'), 'utf8'));
const cheias = base.fotos.filter((f) => f.modo === 'cheia');
const E = {nome: 'Galeria', fonte: 'Montserrat', peso: 800, tam: 66, maius: false, leg: 'karaoke', zoom: 1.09, trans: 'fade', tdur: .2,
  colagem: false, cartao: 'branco', fundo: 'bolhas', sombra: .45, vinheta: false};
const efeitos = JSON.parse(fs.readFileSync(path.join(AQUI, 'efeitos.json'), 'utf8'));
const pedidos = process.argv.slice(2);
const lista = efeitos.filter((e) => pedidos.length ? pedidos.includes(e.id) : !fs.existsSync(path.join(OUT, e.id + '.mp4')));
const serveUrl = await bundle({entryPoint: path.join(AQUI, 'src', 'index.ts'), publicDir: AMOSTRA});
for (const ef of lista) {
  const p = {...base, E, total: 3, durVoz: 3, grupos: [], semAudio: true, efeitos: {}, cartoes: [], fotos: cheias.slice(0, 2), cuts: [0, 1.2]};
  if (ef.cat === 'transicao') p.efeitos.transicao = ef.id;
  if (ef.cat === 'camera') { p.efeitos.camera = ef.id; p.fotos = cheias.slice(0, 1); p.cuts = [0]; }
  if (ef.cat === 'texto' || ef.cat === 'destaque') { p.efeitos[ef.cat] = ef.id; p.fotos = cheias.slice(1, 2); p.cuts = [0]; p.cartoes = [{t: .5, d: 2.5, titulo: 'Dica do dia', texto: 'Comece hoje'}]; }
  if (ef.cat === 'fundo') { p.efeitos.fundo = [ef.id]; p.fotos = cheias.slice(0, 1); p.cuts = [0]; }
  const composition = await selectComposition({serveUrl, id: 'Estudio', inputProps: p});
  const t0 = Date.now();
  await renderMedia({composition, serveUrl, codec: 'h264', crf: 26, scale: .4, outputLocation: path.join(OUT, ef.id + '.mp4'), inputProps: p, concurrency: 3, muted: true});
  execFileSync('ffmpeg', ['-v', 'error', '-y', '-ss', '1.6', '-i', path.join(OUT, ef.id + '.mp4'), '-frames:v', '1', '-q:v', '4', path.join(OUT, ef.id + '.jpg')]);
  console.log(`prévia ${ef.id} ok (${((Date.now() - t0) / 1000).toFixed(0)} s)`);
}
console.log('GALERIA OK');
