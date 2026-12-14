// MODO DIRETOR — o filme é montado a partir de um plano de cenas (escrito pelo Claude ou pelo plano de reserva).
// Cada cena é um "tipo" da biblioteca abaixo; legenda karaokê sincronizada com a voz por cima de tudo.
import React from 'react';
import {AbsoluteFill, Audio, Easing, Img, OffthreadVideo, Sequence, staticFile, useCurrentFrame} from 'remotion';
import {loadFont as montserrat} from '@remotion/google-fonts/Montserrat';
import {loadFont as playfair} from '@remotion/google-fonts/PlayfairDisplay';
import {loadFont as emojiFont} from '@remotion/google-fonts/NotoColorEmoji';
import {loadFont as poppins} from '@remotion/google-fonts/Poppins';
import {loadFont as inter} from '@remotion/google-fonts/Inter';
import {loadFont as cormorant} from '@remotion/google-fonts/CormorantGaramond';
import {loadFont as raleway} from '@remotion/google-fonts/Raleway';
import {loadFont as oswald} from '@remotion/google-fonts/Oswald';
import {loadFont as dmSerif} from '@remotion/google-fonts/DMSerifDisplay';
import {loadFont as dmSans} from '@remotion/google-fonts/DMSans';
import {loadFont as lora} from '@remotion/google-fonts/Lora';
import {loadFont as nunito} from '@remotion/google-fonts/Nunito';
import MAPA from './mapa-es.json';

const op = {subsets: ['latin', 'latin-ext']} as any;
montserrat('normal', {weights: ['500', '600', '700', '800', '900'], ...op});
playfair('normal', {weights: ['700', '900'], ...op});
playfair('italic', {weights: ['400', '700'], ...op});
emojiFont('normal', {subsets: ['emoji']} as any);
poppins('normal', {weights: ['600', '800', '900'], ...op}); poppins('italic', {weights: ['400', '700'], ...op});
inter('normal', {weights: ['500', '600', '700', '800', '900'], ...op});
cormorant('normal', {weights: ['600', '700'], ...op}); cormorant('italic', {weights: ['500', '700'], ...op});
raleway('normal', {weights: ['500', '600', '700', '800', '900'], ...op});
oswald('normal', {weights: ['400', '500', '600', '700'], ...op});
dmSerif('normal', {weights: ['400'], ...op}); dmSerif('italic', {weights: ['400'], ...op});
dmSans('normal', {weights: ['500', '600', '700', '800', '900'], ...op});
lora('normal', {weights: ['600', '700'], ...op}); lora('italic', {weights: ['400', '600'], ...op});
nunito('normal', {weights: ['500', '600', '700', '800', '900'], ...op});
const EMO = '"Noto Color Emoji"';
// 🔤 "visual de letra" de cada vídeo: par de fontes (título / corpo), caixa das frases, legenda, cor e tamanho — escolhido pelo estúdio
const PARES: Record<string, [string, string]> = {
  classico: ['"Playfair Display", serif', '"Montserrat", sans-serif'],
  moderno: ['"Poppins", sans-serif', '"Inter", sans-serif'],
  elegante: ['"Cormorant Garamond", serif', '"Raleway", sans-serif'],
  impacto: ['"Oswald", sans-serif', '"DM Sans", sans-serif'],
  revista: ['"DM Serif Display", serif', '"DM Sans", sans-serif'],
  aconchego: ['"Lora", serif', '"Nunito", sans-serif'],
};
export type Letra = {par?: string; caixa?: string; legenda?: string; cor?: string; tam?: number};
let MONT = `"Montserrat", ${EMO}, sans-serif`;
let PLAY = `"Playfair Display", ${EMO}, serif`;
let TAM = 1, CAIXA = 'livre', LEG = 'sombra', COR = '#f3c46b';
// 🎨 tom da paleta: tarja escura puxada para a cor do vídeo; visto (✓) escuro em cor clara, branco em cor escura
const rgb = (h: string) => { const x = (h || '#f3c46b').replace('#', ''); return [0, 2, 4].map(k => parseInt(x.slice(k, k + 2), 16) || 0); };
const tarjaCor = () => { const [r, g, b] = rgb(COR); return `rgba(${Math.round(r * .28)},${Math.round(g * .28)},${Math.round(b * .28)},.62)`; };
const tintaSobre = (h: string) => { const [r, g, b] = rgb(h); return (r * .299 + g * .587 + b * .114) > 150 ? '#14210f' : '#ffffff'; };
const usarLetra = (l: Letra | undefined, cor: string) => {
  const par = PARES[(l && l.par) || 'classico'] || PARES.classico;
  PLAY = `${par[0].split(',')[0]}, ${EMO}, ${par[0].split(',').slice(1).join(',')}`;
  MONT = `${par[1].split(',')[0]}, ${EMO}, ${par[1].split(',').slice(1).join(',')}`;
  TAM = Math.min(1.2, Math.max(.85, (l && l.tam) || 1));
  CAIXA = (l && l.caixa) || 'livre'; LEG = (l && l.legenda) || 'sombra'; COR = cor;
};

// ---------------------------------------------------------------- tipos
export type Midia = {id: string; src: string; tipo: 'foto' | 'video'};
export type Cena = {tipo: string; de: number; ate: number; midia?: string; midias?: string[]; texto?: string; texto2?: string;
  palavras?: string[]; itens?: string[]; valor?: number; prefixo?: string; sufixo?: string; posicao?: 'alto' | 'centro' | 'baixo';
  entrada?: string; luz?: boolean; desenho?: string; relogio?: boolean; emoji?: string; valores?: number[]; cidade?: string; destino?: string};
type Palavra = {text: string; start: number; end: number};
export type PropsDiretor = {total: number; durVoz: number; finalEm: number; clima?: 'quente' | 'neutro' | 'frio';
  cfg: Record<string, string>; temLogo: boolean; temFoto: boolean; midias: Midia[]; cenas: Cena[];
  grupos: {st: number; en: number; words: Palavra[]}[]; fala?: string | null; finalTexto?: string; semAudio?: boolean; letra?: Letra};

const EZ = {lin: (x: number) => x, out3: Easing.out(Easing.cubic), out4: Easing.out(Easing.poly(4)), sine: Easing.inOut(Easing.sin), back: Easing.out(Easing.back(1.6))};
const tw = (t: number, t0: number, d: number, a: number, b: number, ez: (x: number) => number = EZ.lin) => {
  if (d <= 0) return t >= t0 ? b : a;
  const k = Math.min(1, Math.max(0, (t - t0) / d));
  return a + (b - a) * ez(k);
};
const useT = () => useCurrentFrame() / 30;
const rnd = (n: number) => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5; return x - Math.floor(x); };
const sombra = '0 6px 40px rgba(0,0,0,.6), 0 2px 8px rgba(0,0,0,.45)';
const SOMBRA_SUAVE = '0 2px 12px rgba(0,0,0,.45), 0 1px 3px rgba(0,0,0,.3)';   // herdada por TODO texto que não tem sombra própria
const FRIO = 'grayscale(.75) contrast(1.15) brightness(.72)';
const QUENTE = 'saturate(1.12) contrast(1.05)';
const SOBRA = 0.7; // quanto a cena fica por baixo da seguinte (para as transições)

// ---------------------------------------------------------------- mídia (foto ou vídeo) com câmera e entrada
const Plano: React.FC<{m?: Midia; de: number; ate: number; entra?: string; filtro?: string; camada: number; z?: [number, number]; x?: [number, number];
  pos?: string; desfoque?: number; fala?: boolean}> = ({m, de, ate, entra = 'corte', filtro = QUENTE, camada, z = [1.04, 1.14], x = [0, 0], pos = '50% 50%', desfoque = 0, fala}) => {
  const t = useT();
  if (!m || t < de - 0.01 || t > ate + SOBRA) return null;
  const d = ate - de + SOBRA;
  let esc = tw(t, de, d, z[0], z[1], EZ.sine);
  const tx = tw(t, de, d, x[0], x[1], EZ.sine);
  let ent = '', opac = 1, blur = desfoque;
  let clip: string | undefined;
  if (entra === 'zoom') { esc *= tw(t, de, .55, 1.7, 1, EZ.out4); opac = tw(t, de, .2, 0, 1); blur += tw(t, de, .5, 28, 0); }
  if (entra === 'chicote') { ent = `translateX(${tw(t, de, .34, 105, 0, EZ.out4)}%)`; blur += tw(t, de, .34, 36, 0); }
  if (entra === 'fade') opac = tw(t, de, .8, 0, 1, EZ.sine);
  if (entra === 'subida') { ent = `translateY(${tw(t, de, .5, 100, 0, EZ.out4)}%)`; blur += tw(t, de, .45, 20, 0); }
  if (entra === 'iris') clip = `circle(${tw(t, de, 1.0, 0, 120, EZ.out3)}% at 50% 50%)`;
  if (entra === 'cortina') { const X = 150 * tw(t, de, .55, 0, 1, EZ.out3); clip = `polygon(0% 0%, ${X}% 0%, ${X - 50}% 100%, 0% 100%)`; }
  const estilo: React.CSSProperties = {width: '100%', height: '100%', objectFit: 'cover', objectPosition: pos,
    transform: `scale(${esc}) translateX(${tx}%)`, filter: `${filtro} ${blur > .3 ? `blur(${blur}px)` : ''}`};
  let corpo: React.ReactNode;
  if (m.tipo === 'foto') corpo = <Img src={staticFile(m.src)} style={estilo} />;
  else if (fala) corpo = <OffthreadVideo src={staticFile(m.src)} muted style={estilo} />;      // fala gravada: tempo do filme = tempo do vídeo
  else corpo = <Sequence from={Math.round(de * 30)} layout="none"><OffthreadVideo src={staticFile(m.src)} muted style={estilo} /></Sequence>;
  return <AbsoluteFill style={{zIndex: camada, overflow: 'hidden', opacity: opac, transform: ent, clipPath: clip}}>{corpo}</AbsoluteFill>;
};

const Luz: React.FC<{em: number; dur?: number; x?: string; y?: string; forca?: number}> = ({em, dur = 1, x = '85%', y = '10%', forca = 1}) => {
  const t = useT();
  if (t < em || t > em + dur) return null;
  return <AbsoluteFill style={{zIndex: 1400, opacity: Math.sin(Math.PI * (t - em) / dur) * forca, mixBlendMode: 'screen',
    background: `radial-gradient(circle at ${x} ${y}, rgba(255,240,200,1) 0%, rgba(255,170,80,.9) 25%, rgba(255,110,40,.4) 55%, rgba(255,90,30,0) 85%)`}} />;
};

// ---------------------------------------------------------------- textos
const TOPO = {alto: 250, centro: 760, baixo: 1080};
const Frase: React.FC<{em: number; ate: number; texto?: string; top: number; estilo: React.CSSProperties; passo?: number; z?: number}> = ({em, ate, texto, top, estilo, passo = .13, z = 1600}) => {
  const t = useT();
  if (!texto || t < em || t > ate + .4) return null;
  const fs = typeof estilo.fontSize === 'number' ? estilo.fontSize * TAM : estilo.fontSize;
  const caixas: Record<string, React.CSSProperties> = {
    tarja: {background: tarjaCor(), padding: '.14em .5em .2em', borderRadius: 22},
    vidro: {background: 'rgba(255,255,255,.13)', backdropFilter: 'blur(14px)', border: '2px solid rgba(255,255,255,.35)', padding: '.14em .5em .2em', borderRadius: 34},
    linha: {borderBottom: `8px solid ${COR}`, paddingBottom: '.12em'},
    etiqueta: {background: COR, color: tintaSobre(COR), textShadow: 'none', padding: '.1em .45em .16em', borderRadius: 6, transform: 'rotate(-1.5deg)', boxShadow: '0 14px 40px rgba(0,0,0,.4)'},
  };
  const cx = caixas[CAIXA];
  const palavras = texto.split(' ').map((w, i) => {
    const k = em + i * passo;
    return <span key={i} style={{display: 'inline-block', marginRight: '.28em', opacity: tw(t, k, .4, 0, 1),
      transform: `translateY(${tw(t, k, .55, 46, 0, EZ.out3)}px)`, filter: `blur(${tw(t, k, .45, 14, 0)}px)`}}>{w}</span>;
  });
  return <div style={{position: 'absolute', left: 70, right: 70, top, zIndex: z, textAlign: 'center', opacity: tw(t, ate - .3, .35, 1, 0), textShadow: sombra, lineHeight: 1.12, ...estilo, fontSize: fs}}>
    {cx ? <span style={{display: 'inline-block', maxWidth: '100%', ...cx, opacity: tw(t, em + .2, .4, 0, 1), transform: `${cx.transform || ''} scale(${tw(t, em + .2, .45, .9, 1, EZ.out3)})`}}>{palavras}</span> : palavras}
  </div>;
};
const Titulo: React.FC<{c: Cena; cor: string; pos?: 'alto' | 'centro' | 'baixo'}> = ({c, cor, pos}) => {
  const top = TOPO[c.posicao || pos || 'alto'];
  return <>
    <Frase em={c.de + .35} ate={c.ate} texto={c.texto} top={top} estilo={{fontFamily: PLAY, fontStyle: 'italic', fontSize: 78, color: '#fff'}} />
    <Frase em={c.de + .35 + (c.texto ? Math.min(.9, c.texto.split(' ').length * .13 + .3) : 0)} ate={c.ate} texto={c.texto2} top={top + (c.texto ? 110 * TAM + (['tarja', 'vidro', 'etiqueta'].includes(CAIXA) ? 22 : 0) : 0)}
      estilo={{fontFamily: PLAY, fontWeight: 900, fontSize: 104, color: cor}} passo={.15} />
  </>;
};

// ---------------------------------------------------------------- biblioteca de cenas
type Ctx = {c: Cena; m: (id?: string) => Midia | undefined; i: number; cor: string; frio: boolean; fala?: string | null};

// 1. BATIDA — palavras que batem na tela, cortes secos, tremor, falha colorida, relógio correndo
const Batida: React.FC<Ctx> = ({c, m, i, cor}) => {
  const t = useT();
  const ms = (c.midias || [c.midia]).map((id) => m(id)).filter(Boolean) as Midia[];
  const ps = c.palavras && c.palavras.length ? c.palavras : (c.texto || '').split(' ');
  const d = c.ate - c.de, passo = d / Math.max(1, ps.length);
  const k = Math.min(ps.length - 1, Math.max(0, Math.floor((t - c.de) / passo)));
  const em = c.de + k * passo;
  const s = tw(t, em, .22, 1.35, 1, EZ.out4), g = tw(t, em, .25, 22, 0, EZ.out3);
  const dentro = t >= c.de && t < c.ate;
  const tremor = dentro ? `translate(${Math.sin(t * 61) * 7}px, ${Math.cos(t * 47) * 6}px)` : undefined;
  const camada = (cor2: string, dx: number, extra: React.CSSProperties = {}) => <div style={{position: 'absolute', left: 30, right: 30, top: 800, textAlign: 'center',
    fontFamily: MONT, fontWeight: 900, fontSize: ps[k] && ps[k].length > 9 ? 100 : 128, letterSpacing: -2, color: cor2, textTransform: 'uppercase',
    transform: `translateX(${dx}px) scale(${s})`, ...extra}}>{ps[k]}</div>;
  const min = Math.floor(tw(t, c.de, d, 6 * 60 + 40, 19 * 60 + 55, Easing.in(Easing.quad)));
  return <>
    <AbsoluteFill style={{zIndex: 100 + i * 10, transform: tremor, pointerEvents: 'none'}}>
      {ms.map((mm, j) => <Plano key={j} m={mm} de={c.de + j * d / ms.length} ate={j === ms.length - 1 ? c.ate : c.de + (j + 1) * d / ms.length - SOBRA + .01}
        filtro={FRIO} camada={j} z={[1.15, 1.3]} />)}
      {dentro ? <AbsoluteFill style={{zIndex: 50, background: 'rgba(40,70,110,.25)', mixBlendMode: 'multiply'}} /> : null}
    </AbsoluteFill>
    {dentro ? <div style={{position: 'absolute', inset: 0, zIndex: 1600, transform: tremor}}>
      {camada('rgba(255,40,60,.85)', -g, {mixBlendMode: 'screen'})}{camada('rgba(40,230,255,.85)', g, {mixBlendMode: 'screen'})}
      {camada('#fff', 0, {textShadow: sombra})}
      {c.relogio !== false ? <div style={{position: 'absolute', left: 0, right: 0, top: 250, textAlign: 'center', fontFamily: MONT, fontWeight: 600,
        fontSize: 64, color: 'rgba(255,255,255,.85)', letterSpacing: 6, textShadow: sombra}}>{String(Math.floor(min / 60)).padStart(2, '0')}:{String(min % 60).padStart(2, '0')}</div> : null}
    </div> : null}
    {cor ? null : null}
  </>;
};

// 2. SILÊNCIO — tela preta e uma frase
const Silencio: React.FC<Ctx> = ({c, i}) => {
  const t = useT();
  return <>
    {t >= c.de && t < c.ate + .3 ? <AbsoluteFill style={{zIndex: 100 + i * 10, background: '#000'}} /> : null}
    <Frase em={c.de + .25} ate={c.ate} texto={c.texto} top={820} estilo={{fontFamily: PLAY, fontStyle: 'italic', fontSize: 86, color: '#fff'}} passo={.18} />
  </>;
};

// 3. ÍRIS — um círculo de luz dourada se abre revelando a imagem
const Iris: React.FC<Ctx> = (x) => {
  const {c, m, i, cor, frio} = x; const t = useT();
  const r = tw(t, c.de, 1.0, 0, 120, EZ.out3) / 100 * Math.hypot(1080, 1920) / Math.SQRT2;
  return <>
    <Plano m={m(c.midia)} de={c.de} ate={c.ate} entra="iris" filtro={frio ? FRIO : QUENTE} camada={100 + i * 10} z={[1.02, 1.16]} fala={c.midia === 'fala'} />
    {t > c.de && t < c.de + 1.15 ? <div style={{position: 'absolute', zIndex: 101 + i * 10, left: 540 - r, top: 960 - r, width: r * 2, height: r * 2, borderRadius: '50%',
      border: `${tw(t, c.de, 1, 14, 2)}px solid ${cor}`, opacity: tw(t, c.de + .65, .5, 1, 0), boxShadow: `0 0 60px ${cor}, inset 0 0 40px ${cor}`}} /> : null}
    <Titulo c={c} cor={cor} />
  </>;
};

// 4. FOTO — imagem em tela cheia, câmera viva, entrada variada e um título
const ENTRADAS = ['fade', 'chicote', 'zoom', 'subida', 'cortina'];
const Foto: React.FC<Ctx> = ({c, m, i, cor, frio}) => {
  const ent = c.entrada || ENTRADAS[i % ENTRADAS.length];
  const cam = i % 3;
  return <>
    <Plano m={m(c.midia)} de={c.de} ate={c.ate} entra={ent} filtro={frio ? FRIO : QUENTE} camada={100 + i * 10} fala={c.midia === 'fala'}
      z={cam === 0 ? [1.04, 1.16] : cam === 1 ? [1.16, 1.04] : [1.12, 1.12]} x={cam === 2 ? [4, -4] : [0, 0]} />
    <Titulo c={c} cor={cor} />
  </>;
};

// 5. GIGANTE — palavra enorme letra por letra (com desenho de raízes opcional)
const RAMOS = (() => {
  const r: {d: string; w: number; k: number}[] = [];
  const ramo = (x: number, y: number, ang: number, len: number, w: number, k: number, n: number, prof: number) => {
    const x2 = x + Math.cos(ang) * len, y2 = y + Math.sin(ang) * len;
    const cx = (x + x2) / 2 + (rnd(n) - .5) * len * .6, cy = (y + y2) / 2 + (rnd(n + 3) - .5) * len * .3;
    r.push({d: `M${x.toFixed(1)} ${y.toFixed(1)} Q${cx.toFixed(1)} ${cy.toFixed(1)} ${x2.toFixed(1)} ${y2.toFixed(1)}`, w, k});
    if (prof > 0) { ramo(x2, y2, ang - .35 - rnd(n + 5) * .3, len * .72, w * .62, k + .32, n * 2 + 1, prof - 1); ramo(x2, y2, ang + .35 + rnd(n + 7) * .3, len * .72, w * .62, k + .32, n * 2 + 2, prof - 1); }
  };
  [-.25, .25, 0].forEach((d, i) => ramo(540 + d * 300, 1110, Math.PI / 2 + d * 1.5, 160, 11, i * .1, i + 1, 3));
  return r;
})();
const Gigante: React.FC<Ctx> = ({c, m, i, cor, frio}) => {
  const t = useT();
  const palavra = c.texto2 || c.texto || '';
  const tam = palavra.length > 9 ? Math.max(110, 1700 / palavra.length) : 200;
  const vis = t >= c.de && t < c.ate + .3;
  return <>
    <Plano m={m(c.midia)} de={c.de} ate={c.ate} entra={c.entrada || 'zoom'} filtro={frio ? FRIO : QUENTE} camada={100 + i * 10} z={[1.08, 1.2]} fala={c.midia === 'fala'} />
    {vis ? <div style={{position: 'absolute', left: 0, right: 0, top: 780, zIndex: 1600, textAlign: 'center', opacity: tw(t, c.ate - .3, .3, 1, 0)}}>
      {c.texto2 && c.texto ? <div style={{fontFamily: MONT, fontWeight: 600, fontSize: 44, letterSpacing: 14, color: '#fff', textTransform: 'uppercase', textShadow: sombra,
        opacity: tw(t, c.de + .3, .4, 0, 1), transform: `translateY(${tw(t, c.de + .3, .5, 20, 0, EZ.out3)}px)`}}>{c.texto}</div> : null}
      <div style={{overflow: 'hidden', paddingBottom: 24, marginTop: -6}}>
        {palavra.split('').map((ch, j) => <span key={j} style={{display: 'inline-block', whiteSpace: 'pre', fontFamily: PLAY, fontWeight: 900, fontSize: tam, color: '#fff', textShadow: sombra,
          transform: `translateY(${tw(t, c.de + .7 + j * .055, .6, 110, 0, EZ.out4)}%)`}}>{ch}</span>)}
      </div>
    </div> : null}
    {vis && c.desenho === 'raizes' ? <svg width="1080" height="1920" style={{position: 'absolute', zIndex: 1590, opacity: tw(t, c.ate - .3, .3, 1, 0), filter: `drop-shadow(0 0 10px ${cor})`}}>
      {RAMOS.map((r, j) => <path key={j} d={r.d} pathLength={1} fill="none" stroke={cor} strokeWidth={r.w} strokeLinecap="round" strokeDasharray="1 1"
        strokeDashoffset={tw(t, c.de + 1.0 + r.k, .55, 1, 0, EZ.out3)} />)}
    </svg> : null}
  </>;
};

// 6. SOL — raios girando, brilho e reflexos de lente
const Sol: React.FC<Ctx> = ({c, m, i, cor}) => {
  const t = useT();
  const vis = t > c.de && t < c.ate + .6;
  const o = tw(t, c.de + .1, 1.0, 0, 1) * tw(t, c.ate, .6, 1, 0);
  const sx = 540, sy = tw(t, c.de, c.ate - c.de, 560, 400, EZ.sine);
  return <>
    <Plano m={m(c.midia)} de={c.de} ate={c.ate} entra={c.entrada || 'fade'} camada={100 + i * 10} z={[1.12, 1.0]} />
    {vis ? <AbsoluteFill style={{zIndex: 101 + i * 10, opacity: o, mixBlendMode: 'screen'}}>
      <AbsoluteFill style={{background: `radial-gradient(circle at 50% ${sy / 19.2}%, rgba(255,225,150,.95) 0%, rgba(255,160,60,.45) 18%, rgba(255,120,40,0) 45%)`}} />
      <div style={{position: 'absolute', left: sx - 1100, top: sy - 1100, width: 2200, height: 2200, borderRadius: '50%', transform: `rotate(${t * 9}deg)`,
        background: 'repeating-conic-gradient(from 0deg, rgba(255,220,150,.22) 0deg 4deg, rgba(255,220,150,0) 4deg 15deg)',
        maskImage: 'radial-gradient(circle, #000 0%, rgba(0,0,0,.5) 25%, transparent 60%)', WebkitMaskImage: 'radial-gradient(circle, #000 0%, rgba(0,0,0,.5) 25%, transparent 60%)'}} />
      {[.35, .6, .85, 1.25].map((g, j) => { const gx = sx + (540 - sx) * 2 * g + (j - 1.5) * 60, gy = sy + (1100 - sy) * 2 * g, r = [70, 40, 110, 55][j];
        return <div key={j} style={{position: 'absolute', left: gx - r, top: gy - r, width: r * 2, height: r * 2, borderRadius: '50%',
          background: ['rgba(255,190,90,.25)', 'rgba(120,220,255,.2)', 'rgba(255,150,80,.14)', 'rgba(200,255,170,.18)'][j], border: '2px solid rgba(255,230,180,.2)'}} />; })}
    </AbsoluteFill> : null}
    <Frase em={c.de + .4} ate={c.ate} texto={c.texto} top={880} estilo={{fontFamily: PLAY, fontStyle: 'italic', fontSize: 100, color: '#fff'}} />
    <Frase em={c.de + .95} ate={c.ate} texto={c.texto2} top={1000} estilo={{fontFamily: PLAY, fontWeight: 900, fontSize: 170, color: cor}} />
  </>;
};

// 7. OPÇÕES — várias imagens em giros rápidos, cada uma com seu rótulo
const Opcoes: React.FC<Ctx> = ({c, m, i, cor, frio}) => {
  const t = useT();
  const ids = c.midias && c.midias.length ? c.midias : [c.midia];
  const n = ids.length, d = (c.ate - c.de) / n;
  return <>
    {ids.map((id, j) => {
      const a = c.de + j * d, b = a + d, rot = (c.itens || [])[j];
      return <React.Fragment key={j}>
        <Plano m={m(id)} de={a} ate={j === n - 1 ? c.ate : b} entra={j === 0 ? (c.entrada || 'chicote') : 'chicote'} filtro={frio ? FRIO : QUENTE}
          camada={100 + i * 10 + j} z={j % 2 ? [1.02, 1.12] : [1.12, 1.02]} />
        {rot && t >= a && t < b ? <div style={{position: 'absolute', left: 0, right: 0, top: 1000, zIndex: 1600, textAlign: 'center'}}>
          <div style={{overflow: 'hidden'}}><div style={{fontFamily: MONT, fontWeight: 900, fontSize: rot.length > 9 ? 110 : 150, color: '#fff', letterSpacing: -2, textShadow: sombra,
            transform: `translateY(${tw(t, a + .1, .45, 105, 0, EZ.out4)}%)`}}>{rot}</div></div>
          <div style={{margin: '6px auto 0', height: 10, borderRadius: 5, background: cor, width: tw(t, a + .3, .5, 0, 360, EZ.out3)}} />
        </div> : null}
      </React.Fragment>;
    })}
    <Frase em={c.de + .2} ate={c.ate} texto={c.texto} top={250} estilo={{fontFamily: PLAY, fontStyle: 'italic', fontSize: 74, color: '#fff'}} />
  </>;
};

// fundo desfocado (para cenas de informação)
const FundoInfo: React.FC<{c: Cena; m: Midia | undefined; i: number; frio: boolean}> = ({c, m, i, frio}) => {
  const t = useT();
  return <>
    <Plano m={m} de={c.de} ate={c.ate} entra="fade" filtro={(frio ? FRIO : QUENTE) + ' brightness(.6)'} desfoque={18} camada={100 + i * 10} z={[1.2, 1.3]} />
    {t >= c.de && t < c.ate + SOBRA ? <AbsoluteFill style={{zIndex: 101 + i * 10, opacity: tw(t, c.de, .6, 0, 1), background: 'linear-gradient(180deg, rgba(8,8,8,.25), rgba(8,8,8,.55))'}} /> : null}
  </>;
};

// 8. CARTÕES 3D — fotos viram no ar como cartas, com rótulo
const Cartoes3D: React.FC<Ctx> = ({c, m, i, cor, frio}) => {
  const t = useT();
  const ids = (c.midias && c.midias.length ? c.midias : [c.midia]).slice(0, 3);
  const n = ids.length;
  const vis = t >= c.de && t < c.ate + .3;
  return <>
    <FundoInfo c={c} m={m(ids[0])} i={i} frio={frio} />
    {vis ? <div style={{position: 'absolute', zIndex: 1500, left: 0, right: 0, top: 560, height: 760, perspective: 1600, opacity: tw(t, c.ate - .3, .3, 1, 0)}}>
      {ids.map((id, j) => {
        const k = c.de + .3 + j * .45, mm = m(id);
        const ang = (j - (n - 1) / 2) * 9, dx = (j - (n - 1) / 2) * 300;
        const w = n === 1 ? 640 : 420, h = n === 1 ? 760 : 600;
        return <div key={j} style={{position: 'absolute', left: 540 - w / 2 + dx, top: (760 - h) / 2 + Math.abs(j - (n - 1) / 2) * 40, width: w, height: h,
          transform: `rotateY(${tw(t, k, .8, 100, 0, EZ.back)}deg) rotateZ(${ang}deg) translateY(${tw(t, k, .8, 120, 0, EZ.out3)}px)`, opacity: tw(t, k, .25, 0, 1),
          borderRadius: 26, overflow: 'hidden', border: '10px solid #fff', boxShadow: '0 30px 70px rgba(0,0,0,.55)', background: '#222'}}>
          {mm ? mm.tipo === 'foto' ? <Img src={staticFile(mm.src)} style={{width: '100%', height: '100%', objectFit: 'cover', filter: QUENTE}} />
            : <OffthreadVideo src={staticFile(mm.src)} muted style={{width: '100%', height: '100%', objectFit: 'cover'}} /> : null}
          {(c.itens || [])[j] ? <div style={{position: 'absolute', left: 0, right: 0, bottom: 0, padding: '18px 10px', background: 'linear-gradient(0deg, rgba(0,0,0,.8), rgba(0,0,0,0))',
            textAlign: 'center', fontFamily: MONT, fontWeight: 800, fontSize: 42, color: '#fff'}}>{(c.itens || [])[j]}</div> : null}
        </div>;
      })}
    </div> : null}
    <Frase em={c.de + .2} ate={c.ate} texto={c.texto} top={250} estilo={{fontFamily: PLAY, fontStyle: 'italic', fontSize: 78, color: '#fff'}} />
    <Frase em={c.de + .6} ate={c.ate} texto={c.texto2} top={360} estilo={{fontFamily: PLAY, fontWeight: 900, fontSize: 96, color: cor}} />
  </>;
};

// 9. NÚMERO — valor que conta na tela (área, preço, prazo…)
const Numero: React.FC<Ctx> = ({c, m, i, cor, frio}) => {
  const t = useT();
  const vis = t >= c.de && t < c.ate + .3;
  const v = c.valor || 0;
  const atual = tw(t, c.de + .3, Math.min(1.6, (c.ate - c.de) * .5), 0, v, EZ.out3);
  const casas = Number.isInteger(v) ? 0 : 1;
  const txt = atual.toLocaleString('pt-BR', {minimumFractionDigits: casas, maximumFractionDigits: casas});
  return <>
    <FundoInfo c={c} m={m(c.midia)} i={i} frio={frio} />
    {vis ? <div style={{position: 'absolute', left: 40, right: 40, top: 640, zIndex: 1600, textAlign: 'center', opacity: tw(t, c.ate - .3, .3, 1, 0)}}>
      <div style={{fontFamily: MONT, fontWeight: 600, fontSize: 46, letterSpacing: 10, color: '#fff', textTransform: 'uppercase', textShadow: sombra, opacity: tw(t, c.de + .1, .4, 0, 1)}}>{c.texto}</div>
      <div style={{fontFamily: MONT, fontWeight: 900, fontSize: 210, lineHeight: 1.05, color: '#fff', letterSpacing: -6, textShadow: sombra,
        transform: `scale(${tw(t, c.de + .2, .5, .6, 1, EZ.back)})`}}>
        {c.prefixo ? <span style={{fontSize: 110, color: cor}}>{c.prefixo} </span> : null}{txt}{c.sufixo ? <span style={{fontSize: 90, color: cor}}> {c.sufixo}</span> : null}
      </div>
      <div style={{margin: '10px auto 0', height: 10, borderRadius: 5, background: cor, width: tw(t, c.de + .6, .7, 0, 520, EZ.out3)}} />
      <div style={{marginTop: 26, fontFamily: PLAY, fontStyle: 'italic', fontSize: 64, color: '#fff', textShadow: sombra, opacity: tw(t, c.de + 1.0, .5, 0, 1)}}>{c.texto2}</div>
    </div> : null}
  </>;
};

// 10. LISTA — itens que entram com um visto (documentos, vantagens, passos)
const Lista: React.FC<Ctx> = ({c, m, i, cor, frio}) => {
  const t = useT();
  const its = (c.itens || []).slice(0, 5);
  const vis = t >= c.de && t < c.ate + .3;
  const passo = Math.min(.9, (c.ate - c.de - .8) / Math.max(1, its.length));
  return <>
    <FundoInfo c={c} m={m(c.midia)} i={i} frio={frio} />
    {vis ? <div style={{position: 'absolute', left: 90, right: 90, top: 470, zIndex: 1600, opacity: tw(t, c.ate - .3, .3, 1, 0)}}>
      {its.map((it, j) => {
        const k = c.de + .5 + j * passo;
        return <div key={j} style={{display: 'flex', alignItems: 'center', gap: 28, marginBottom: 34, opacity: tw(t, k, .3, 0, 1), transform: `translateX(${tw(t, k, .45, -80, 0, EZ.out4)}px)`}}>
          <div style={{flex: '0 0 84px', height: 84, borderRadius: '50%', background: cor, display: 'flex', alignItems: 'center', justifyContent: 'center',
            transform: `scale(${tw(t, k + .1, .4, 0, 1, EZ.back)})`, boxShadow: '0 8px 24px rgba(0,0,0,.4)'}}>
            <svg width="46" height="46" viewBox="0 0 24 24"><path d="M4 12.5l5 5L20 6.5" fill="none" stroke={tintaSobre(cor)} strokeWidth={3.4} strokeLinecap="round" strokeLinejoin="round"
              pathLength={1} strokeDasharray="1 1" strokeDashoffset={tw(t, k + .25, .3, 1, 0)} /></svg>
          </div>
          <div style={{fontFamily: MONT, fontWeight: 800, fontSize: it.length > 22 ? 50 : 60, color: '#fff', lineHeight: 1.1, textShadow: sombra}}>{it}</div>
        </div>;
      })}
    </div> : null}
    <Frase em={c.de + .15} ate={c.ate} texto={c.texto} top={250} estilo={{fontFamily: PLAY, fontWeight: 900, fontSize: 84, color: '#fff'}} />
  </>;
};

// 11. MAPA — o Espírito Santo desenhado, câmera voa até a cidade, alfinete cai, linha até outra cidade com a distância
const semAcento = (x: string) => x.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().trim();
type CidadeMapa = {x: number; y: number; lat: number; lon: number; d: string};
const CIDADES = (MAPA as any).cidades as Record<string, CidadeMapa>;
const acharCidade = (n?: string): [string, CidadeMapa] | null => {
  if (!n) return null;
  const k = Object.keys(CIDADES).find((c) => semAcento(c) === semAcento(n)) || Object.keys(CIDADES).find((c) => semAcento(c).includes(semAcento(n)));
  return k ? [k, CIDADES[k]] : null;
};
const km = (a: CidadeMapa, b: CidadeMapa) => {
  const R = 6371, r = Math.PI / 180, dLa = (b.lat - a.lat) * r, dLo = (b.lon - a.lon) * r;
  const h = Math.sin(dLa / 2) ** 2 + Math.cos(a.lat * r) * Math.cos(b.lat * r) * Math.sin(dLo / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(h));
};
const Mapa: React.FC<Ctx> = ({c, m, i, cor, frio}) => {
  const t = useT();
  const alvo = acharCidade(c.cidade) || acharCidade('Castelo')!;
  const dest = c.destino === '' ? null : acharCidade(c.destino || 'Vitória');
  const vis = t >= c.de && t < c.ate + SOBRA;
  const W = (MAPA as any).w as number, H = (MAPA as any).h as number;
  const L = 780, S = L / W, AH = H * S;            // tamanho do mapa na tela
  const par = dest && dest[0] !== alvo[0];
  const zoom = tw(t, c.de + 1.0, 1.4, 1, par ? 1.3 : 1.55, EZ.sine);
  // foco: a cidade, ou o meio do caminho entre as duas cidades
  const [cx, cy] = par ? [(alvo[1].x * .6 + dest![1].x * .4) * S, (alvo[1].y * .6 + dest![1].y * .4) * S] : [alvo[1].x * S, alvo[1].y * S];
  const ox = tw(t, c.de + 1.0, 1.4, 0, L / 2 - cx, EZ.sine), oy = tw(t, c.de + 1.0, 1.4, 0, AH / 2 - cy, EZ.sine);
  const queda = c.de + 1.7;
  const dist = dest && dest[0] !== alvo[0] ? Math.round(km(alvo[1], dest[1]) * 1.3 / 10) * 10 : 0;
  const tLinha = c.de + 2.3;
  return <>
    {m(c.midia) ? <FundoInfo c={c} m={m(c.midia)} i={i} frio={frio} /> : null}
    {vis ? <AbsoluteFill style={{zIndex: 101 + i * 10, background: m(c.midia) ? 'rgba(6,24,30,.55)' : 'radial-gradient(circle at 50% 45%, #12434d 0%, #06181e 75%)',
      opacity: tw(t, c.de, .4, 0, 1) * tw(t, c.ate, SOBRA, 1, 0)}} /> : null}
    {vis ? <div style={{position: 'absolute', zIndex: 1500, left: (1080 - L) / 2, top: 1920 / 2 - AH / 2 + 40, width: L, height: AH,
      opacity: tw(t, c.ate, .35, 1, 0), transform: `translate(${ox * zoom}px, ${oy * zoom}px) scale(${zoom})`, transformOrigin: `${cx}px ${cy}px`}}>
      <svg width={L} height={AH} viewBox={`0 0 ${W} ${H}`} style={{overflow: 'visible'}}>
        <defs><filter id={`br${i}`}><feGaussianBlur stdDeviation="8" /></filter></defs>
        <path d={(MAPA as any).uf} fill="rgba(255,255,255,.07)" stroke={cor} strokeWidth={10} filter={`url(#br${i})`} opacity={tw(t, c.de + .6, .6, 0, .7)} />
        <path d={(MAPA as any).uf} fill={`rgba(255,255,255,${tw(t, c.de + .5, .7, 0, .1)})`} stroke="#fff" strokeWidth={3.5} strokeLinejoin="round"
          pathLength={1} strokeDasharray="1 1" strokeDashoffset={tw(t, c.de, 1.0, 1, 0, EZ.out3)} />
        {Object.entries(CIDADES).map(([n, cc]) => <path key={n} d={cc.d} fill={n === alvo[0] ? cor : 'none'} fillOpacity={n === alvo[0] ? tw(t, queda, .5, 0, .55) : 0}
          stroke="rgba(255,255,255,.22)" strokeWidth={1.1} opacity={tw(t, c.de + .7, .6, 0, 1)} />)}
        {dist ? <>
          <line x1={alvo[1].x} y1={alvo[1].y} x2={alvo[1].x + (dest![1].x - alvo[1].x) * tw(t, tLinha, .9, 0, 1, EZ.out3)} y2={alvo[1].y + (dest![1].y - alvo[1].y) * tw(t, tLinha, .9, 0, 1, EZ.out3)}
            stroke={cor} strokeWidth={4 / zoom} strokeDasharray={`${10 / zoom} ${8 / zoom}`} strokeLinecap="round" />
          <circle cx={dest![1].x} cy={dest![1].y} r={9 / zoom} fill="#fff" opacity={tw(t, tLinha + .8, .2, 0, 1)} />
          <text x={dest![1].x + 14 / zoom} y={dest![1].y + 6 / zoom} fontFamily={MONT} fontWeight={800} fontSize={46 / zoom} fill="#fff" stroke="rgba(0,0,0,.6)" strokeWidth={6 / zoom} paintOrder="stroke" opacity={tw(t, tLinha + .85, .3, 0, 1)}>{dest![0]}</text>
        </> : null}
        {[0, 1].map((k) => { const f = ((t - queda - .3 - k * .6) % 1.2 + 1.2) % 1.2; return t > queda + .3 ?
          <circle key={k} cx={alvo[1].x} cy={alvo[1].y} r={(8 + f * 45) / zoom} fill="none" stroke={cor} strokeWidth={3 / zoom} opacity={1 - f / 1.2} /> : null; })}
        <g transform={`translate(${alvo[1].x}, ${alvo[1].y + tw(t, queda, .55, -260, 0, EZ.back)}) scale(${1 / zoom})`} opacity={tw(t, queda, .15, 0, 1)}>
          <path d="M0 0 C -10 -22 -30 -34 -30 -58 A 30 30 0 1 1 30 -58 C 30 -34 10 -22 0 0 Z" fill={cor} stroke="#fff" strokeWidth={4} />
          <circle cx={0} cy={-58} r={11} fill="#fff" />
        </g>
      </svg>
    </div> : null}
    {vis ? <div style={{position: 'absolute', zIndex: 1600, left: 0, right: 0, top: 1210, textAlign: 'center', opacity: tw(t, queda + .2, .4, 0, 1) * tw(t, c.ate, .3, 1, 0),
      transform: `translateY(${tw(t, queda + .2, .5, 30, 0, EZ.out3)}px)`}}>
      <div style={{display: 'inline-block', padding: '14px 36px', borderRadius: 60, background: 'rgba(0,0,0,.55)', border: `3px solid ${cor}`,
        fontFamily: MONT, fontWeight: 900, fontSize: 58, color: '#fff', letterSpacing: 1}}>📍 {alvo[0]}</div>
      {dist ? <div style={{marginTop: 18, fontFamily: MONT, fontWeight: 700, fontSize: 40, color: cor, textShadow: sombra, opacity: tw(t, tLinha + .9, .4, 0, 1)}}>
        ≈ {dist} km de {dest![0]}</div> : null}
    </div> : null}
    <Frase em={c.de + .2} ate={c.ate} texto={c.texto} top={230} estilo={{fontFamily: PLAY, fontStyle: 'italic', fontSize: 76, color: '#fff'}} />
    <Frase em={c.de + .5} ate={c.ate} texto={c.texto2} top={335} estilo={{fontFamily: PLAY, fontWeight: 900, fontSize: 92, color: cor}} />
  </>;
};

// 12. GRÁFICO — barras que crescem com os valores contando (comparar preços, áreas, rendimentos)
const Grafico: React.FC<Ctx> = ({c, m, i, cor, frio}) => {
  const t = useT();
  const its = (c.itens || []).slice(0, 5), vs = (c.valores || []).slice(0, its.length);
  const max = Math.max(1, ...vs), maior = vs.indexOf(Math.max(...vs));
  const vis = t >= c.de && t < c.ate + .3;
  const fmt = (v: number) => v.toLocaleString('pt-BR', {maximumFractionDigits: Number.isInteger(v) ? 0 : 1});
  return <>
    <FundoInfo c={c} m={m(c.midia)} i={i} frio={frio} />
    {vis ? <div style={{position: 'absolute', left: 80, right: 80, top: 520, zIndex: 1600, opacity: tw(t, c.ate - .3, .3, 1, 0),
      background: 'rgba(0,0,0,.42)', borderRadius: 36, padding: '50px 46px 20px', border: '2px solid rgba(255,255,255,.15)'}}>
      {its.map((it, j) => {
        const k = c.de + .4 + j * .35, v = vs[j] || 0, f = tw(t, k, 1.0, 0, 1, EZ.out3), dest = j === maior;
        return <div key={j} style={{marginBottom: 40, opacity: tw(t, k, .3, 0, 1)}}>
          <div style={{display: 'flex', justifyContent: 'space-between', fontFamily: MONT, fontWeight: 800, fontSize: 44, color: '#fff', marginBottom: 12}}>
            <span>{it}</span><span style={{color: dest ? cor : '#fff'}}>{c.prefixo ? c.prefixo + ' ' : ''}{fmt(v * f)}{c.sufixo ? ' ' + c.sufixo : ''}</span>
          </div>
          <div style={{height: 46, borderRadius: 23, background: 'rgba(255,255,255,.12)', overflow: 'hidden'}}>
            <div style={{height: '100%', width: `${(v / max) * 100 * f}%`, borderRadius: 23,
              background: dest ? `linear-gradient(90deg, ${cor}, #fff3c4)` : 'linear-gradient(90deg, rgba(255,255,255,.55), rgba(255,255,255,.85))',
              boxShadow: dest ? `0 0 30px ${cor}` : 'none'}} />
          </div>
        </div>;
      })}
    </div> : null}
    <Frase em={c.de + .15} ate={c.ate} texto={c.texto} top={250} estilo={{fontFamily: PLAY, fontWeight: 900, fontSize: 84, color: '#fff'}} />
    <Frase em={c.de + .5} ate={c.ate} texto={c.texto2} top={1180} estilo={{fontFamily: PLAY, fontStyle: 'italic', fontSize: 64, color: cor}} />
  </>;
};

// 13. ANTES × DEPOIS — duas imagens, uma cortina desliza revelando a segunda
const Comparar: React.FC<Ctx> = ({c, m, i, cor, frio}) => {
  const t = useT();
  const [a, b] = [m((c.midias || [])[0] || c.midia), m((c.midias || [])[1] || (c.midias || [])[0] || c.midia)];
  const [ra, rb] = [(c.itens || [])[0] || 'ANTES', (c.itens || [])[1] || 'DEPOIS'];
  const vis = t >= c.de && t < c.ate + SOBRA;
  const meio = c.de + (c.ate - c.de) * .45;
  const X = tw(t, meio - .4, 1.1, 100, 0, EZ.sine) - Math.sin(Math.max(0, t - meio - .7) * 2.2) * 6 * tw(t, meio + .7, .4, 0, 1);
  const rot = (txt: string, lado: 'l' | 'r', o: number) => <div style={{position: 'absolute', top: 300, [lado === 'l' ? 'left' : 'right']: 60, zIndex: 1600, opacity: o,
    padding: '12px 30px', borderRadius: 14, background: lado === 'l' ? 'rgba(0,0,0,.6)' : cor, color: lado === 'l' ? '#fff' : '#1b1b1b',
    fontFamily: MONT, fontWeight: 900, fontSize: 46, letterSpacing: 4, textTransform: 'uppercase'}}>{txt}</div>;
  return <>
    <Plano m={a} de={c.de} ate={c.ate} entra="fade" filtro={'grayscale(.55) brightness(.85)'} camada={100 + i * 10} z={[1.05, 1.1]} />
    {vis ? <AbsoluteFill style={{zIndex: 102 + i * 10, clipPath: `inset(0 0 0 ${X}%)`}}>
      <Plano m={b} de={c.de} ate={c.ate} filtro={QUENTE + ' saturate(1.2)'} camada={1} z={[1.1, 1.05]} />
    </AbsoluteFill> : null}
    {vis && X < 99.5 && X > .5 ? <div style={{position: 'absolute', zIndex: 1550, top: 0, bottom: 0, left: `${X}%`, width: 8, marginLeft: -4, background: '#fff', boxShadow: '0 0 30px rgba(0,0,0,.6)'}}>
      <div style={{position: 'absolute', top: 900, left: -38, width: 84, height: 84, borderRadius: '50%', background: '#fff', display: 'flex', alignItems: 'center', justifyContent: 'center',
        fontFamily: MONT, fontWeight: 900, fontSize: 36, color: '#222'}}>⟷</div></div> : null}
    {vis ? <>{rot(ra, 'l', tw(t, c.de + .3, .4, 0, 1) * tw(t, meio + .3, .4, 1, 0))}{rot(rb, 'r', tw(t, meio + .4, .4, 0, 1) * tw(t, c.ate, .3, 1, 0))}</> : null}
    <Titulo c={c} cor={cor} pos="baixo" />
  </>;
};

// 14. PASSO A PASSO — números grandes ligados por uma linha que se desenha
const Passos: React.FC<Ctx> = ({c, m, i, cor, frio}) => {
  const t = useT();
  const its = (c.itens || []).slice(0, 4), n = its.length;
  const vis = t >= c.de && t < c.ate + .3;
  const passo = Math.min(1.0, (c.ate - c.de - .9) / Math.max(1, n));
  const gap = n > 3 ? 210 : 250, y0 = 520;
  return <>
    <FundoInfo c={c} m={m(c.midia)} i={i} frio={frio} />
    {vis ? <div style={{position: 'absolute', left: 0, right: 0, top: 0, bottom: 0, zIndex: 1600, opacity: tw(t, c.ate - .3, .3, 1, 0)}}>
      <div style={{position: 'absolute', left: 168, top: y0 + 60, width: 8, borderRadius: 4, background: cor,
        height: Math.max(0, (n - 1) * gap * tw(t, c.de + .5, Math.max(.3, passo * (n - 1)), 0, 1, EZ.lin))}} />
      {its.map((it, j) => {
        const k = c.de + .5 + j * passo;
        return <div key={j} style={{position: 'absolute', left: 110, right: 70, top: y0 + j * gap, display: 'flex', alignItems: 'center', gap: 40,
          opacity: tw(t, k, .3, 0, 1)}}>
          <div style={{flex: '0 0 124px', height: 124, borderRadius: '50%', background: cor, color: tintaSobre(cor), fontFamily: MONT, fontWeight: 900, fontSize: 66,
            display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: `0 0 0 10px rgba(0,0,0,.35), 0 10px 30px rgba(0,0,0,.5)`,
            transform: `scale(${tw(t, k, .45, 0, 1, EZ.back)})`}}>{j + 1}</div>
          <div style={{fontFamily: MONT, fontWeight: 800, fontSize: it.length > 20 ? 52 : 62, color: '#fff', lineHeight: 1.1, textShadow: sombra,
            transform: `translateX(${tw(t, k + .1, .45, 60, 0, EZ.out4)}px)`}}>{it}</div>
        </div>;
      })}
    </div> : null}
    <Frase em={c.de + .15} ate={c.ate} texto={c.texto} top={250} estilo={{fontFamily: PLAY, fontWeight: 900, fontSize: 84, color: '#fff'}} />
  </>;
};

// EMOJI — qualquer cena pode ter um emoji que salta na tela
const Emoji: React.FC<{c: Cena; i: number}> = ({c, i}) => {
  const t = useT();
  if (!c.emoji || t < c.de + .4 || t > c.ate) return null;
  const info = ['grafico', 'passos', 'lista', 'numero', 'mapa', 'cartoes3d', 'opcoes'].includes(c.tipo);
  const k = c.de + .45, lado = info ? 'right' : i % 2 ? 'left' : 'right';
  return <div style={{position: 'absolute', zIndex: 1620, top: info ? 95 : 560 + (i % 3) * 60, [lado]: info ? 40 : 70, fontFamily: EMO, fontSize: info ? 130 : 190, lineHeight: 1,
    filter: 'drop-shadow(0 12px 24px rgba(0,0,0,.45))', opacity: tw(t, c.ate - .25, .25, 1, 0),
    transform: `scale(${tw(t, k, .55, 0, 1, EZ.back)}) rotate(${Math.sin((t - k) * 3) * 8 * tw(t, k + .5, .3, 0, 1) + tw(t, k, .55, lado === 'left' ? -40 : 40, 0, EZ.out3)}deg)
      translateY(${Math.sin((t - k) * 2.4) * 10}px)`}}>{c.emoji}</div>;
};

const CENAS: Record<string, React.FC<Ctx>> = {batida: Batida, silencio: Silencio, iris: Iris, foto: Foto, video: Foto, gigante: Gigante, sol: Sol,
  opcoes: Opcoes, cartoes3d: Cartoes3D, numero: Numero, lista: Lista, mapa: Mapa, grafico: Grafico, comparar: Comparar, passos: Passos};

// ---------------------------------------------------------------- legenda karaokê (a voz)
const Legenda: React.FC<{grupos: PropsDiretor['grupos']; ate: number; cor: string; esconder: (t: number) => boolean}> = ({grupos, ate, cor, esconder}) => {
  const t = useT();
  if (t > ate || esconder(t)) return null;
  const g = grupos.find((x) => t >= x.st && t < x.en);
  if (!g) return null;
  const base: React.CSSProperties = {position: 'absolute', left: 60, right: 60, top: 1440, zIndex: 1700, textAlign: 'center', fontFamily: MONT, fontWeight: 800, fontSize: 62 * TAM, lineHeight: 1.2,
    opacity: tw(t, g.st, .12, 0, 1), transform: `translateY(${tw(t, g.st, .2, 18, 0, EZ.out3)}px)`};
  const agora = (w: Palavra) => t >= w.start && t < w.end;
  const sh = '0 4px 24px rgba(0,0,0,.8)';
  const est = (w: Palavra): React.CSSProperties => {
    const on = t >= w.start, ag = agora(w);
    const b: React.CSSProperties = {display: 'inline-block', margin: '0 .17em', transformOrigin: '50% 80%', transform: `scale(${ag ? 1.08 : 1})`};
    if (LEG === 'caixa') return {...b, color: on ? '#151515' : 'rgba(0,0,0,.42)', textShadow: 'none', padding: '0 .12em', borderRadius: 10, background: ag ? cor : 'transparent'};
    if (LEG === 'contorno') return {...b, color: ag ? cor : '#fff', opacity: on ? 1 : .6, WebkitTextStroke: '10px #000', paintOrder: 'stroke fill', textShadow: sh, transform: `scale(${ag ? 1.14 : 1})`} as React.CSSProperties;
    if (LEG === 'pilula') return {...b, color: ag ? '#151515' : on ? '#fff' : 'rgba(255,255,255,.6)', textShadow: ag ? 'none' : sh, padding: '0 .22em .04em', borderRadius: 999, background: ag ? cor : 'transparent'};
    if (LEG === 'faixa') return {...b, color: ag ? cor : on ? '#fff' : 'rgba(255,255,255,.55)', textShadow: 'none'};
    return {...b, color: on ? '#fff' : 'rgba(255,255,255,.55)', textShadow: on ? `${sh}, 0 0 2px #000` : sh, borderBottom: ag ? `6px solid ${cor}` : '6px solid transparent'};
  };
  const ws = g.words.map((w, j) => <span key={j} style={est(w)}>{w.text}</span>);
  if (LEG === 'caixa') return <div style={base}><span style={{display: 'inline-block', background: '#fff', borderRadius: 24, padding: '10px 22px 14px', boxShadow: '0 14px 40px rgba(0,0,0,.4)'}}>{ws}</span></div>;
  if (LEG === 'contorno') return <div style={{...base, fontWeight: 900, fontSize: 70 * TAM, textTransform: 'uppercase', letterSpacing: 1}}>{ws}</div>;
  if (LEG === 'faixa') return <div style={{...base, left: 0, right: 0, padding: '18px 60px 24px', background: 'rgba(0,0,0,.62)', borderTop: `4px solid ${cor}`}}>{ws}</div>;
  return <div style={base}>{ws}</div>;
};

// pólen dourado
const Polen: React.FC<{de: number; ate: number; z: number}> = ({de, ate, z}) => {
  const t = useT();
  if (t < de || t > ate) return null;
  const o = tw(t, de, .8, 0, 1) * tw(t, ate - .6, .6, 1, 0);
  return <AbsoluteFill style={{zIndex: z, opacity: o, pointerEvents: 'none'}}>
    {Array.from({length: 30}, (_, i) => {
      const v = 25 + rnd(i + 50) * 70, tam = 4 + rnd(i + 90) * 11, prof = rnd(i + 33);
      const y = ((rnd(i + 20) * 2200 - v * t) % 2200 + 2200) % 2200 - 140;
      return <div key={i} style={{position: 'absolute', left: rnd(i) * 1080 + Math.sin(t * (.5 + rnd(i + 4)) + i) * 40, top: y, width: tam, height: tam, borderRadius: '50%',
        background: '#ffe2a0', opacity: .3 + prof * .5, filter: `blur(${prof < .3 ? 3 : .5}px)`, boxShadow: `0 0 ${tam * 2.5}px rgba(255,200,110,.9)`}} />;
    })}
  </AbsoluteFill>;
};

// ---------------------------------------------------------------- final (chamado com a foto e o WhatsApp)
const Final: React.FC<{p: PropsDiretor; fundo?: Midia; cor: string}> = ({p, fundo, cor}) => {
  const t = useT();
  const a = p.finalEm;
  if (t < a - .05) return null;
  const ent = (k: number, d = .55) => ({opacity: tw(t, k, .4, 0, 1), transform: `translateY(${tw(t, k, d, 40, 0, EZ.out3)}px)`});
  const foto = tw(t, a + 1.0, .7, 0, 1, EZ.back);
  const pulso = 1 + .035 * Math.max(0, Math.sin((t - (a + 2.6)) * 4)) * (t > a + 2.6 ? 1 : 0);
  const cfg = p.cfg;
  const topoNome = p.temFoto ? 920 : 640;
  return <AbsoluteFill style={{zIndex: 2000, opacity: tw(t, a - .05, .4, 0, 1)}}>
    <AbsoluteFill style={{overflow: 'hidden', background: cfg.cor_escura || '#111'}}>
      {fundo && fundo.tipo === 'foto' ? <Img src={staticFile(fundo.src)} style={{width: '100%', height: '100%', objectFit: 'cover', filter: 'blur(26px) brightness(.55) saturate(1.2)',
        transform: `scale(${tw(t, a, 8, 1.15, 1.25)})`}} /> : null}
    </AbsoluteFill>
    <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(20,12,4,.35) 0%, rgba(20,12,4,.15) 40%, rgba(20,12,4,.65) 100%)'}} />
    <Polen de={a + .2} ate={p.total + 1} z={5} />
    <div style={{position: 'absolute', left: 60, right: 60, top: 250, textAlign: 'center', fontFamily: PLAY, fontStyle: 'italic', fontWeight: 400,
      fontSize: (p.finalTexto || '').length > 26 ? 64 : 80, color: '#fff',
      lineHeight: 1.1, textShadow: sombra, ...ent(a + .1)}}>{p.finalTexto || 'Fale comigo'}</div>
    {p.temFoto ? <div style={{position: 'absolute', left: 540 - 190, top: 480, width: 380, height: 380, borderRadius: '50%', overflow: 'hidden', border: `8px solid ${cor}`,
      boxShadow: '0 20px 60px rgba(0,0,0,.5)', transform: `scale(${foto})`}}>
      <Img src={staticFile('assets/foto.jpg')} style={{width: '100%', height: '100%', objectFit: 'cover', objectPosition: '50% 18%'}} />
    </div> : null}
    <div style={{position: 'absolute', left: 0, right: 0, top: topoNome, textAlign: 'center', fontFamily: MONT, ...((cfg.nome || '').startsWith('@') ? {fontWeight: 500, fontSize: 58, letterSpacing: 2, top: topoNome + 18} : {fontWeight: 900, fontSize: 92, letterSpacing: -1}), ...ent(a + 1.3)}}>
      <span style={{backgroundImage: `linear-gradient(100deg, #fff 0%, #fff 40%, ${cor} 48%, #fffbe8 52%, #fff 60%, #fff 100%)`, backgroundSize: '300% 100%',
        backgroundPosition: `${tw(t, a + 1.9, 1.1, 100, 0, EZ.sine)}% 0`, WebkitBackgroundClip: 'text', backgroundClip: 'text', color: 'transparent', textShadow: 'none',
        filter: 'drop-shadow(0 6px 24px rgba(0,0,0,.6))'}}>{cfg.nome}</span></div>
    <div style={{position: 'absolute', left: 0, right: 0, top: topoNome + 115, textAlign: 'center', fontFamily: MONT, fontWeight: 700, fontSize: 44, color: cor, textShadow: sombra, ...ent(a + 1.6)}}>{cfg.cargo}</div>
    {cfg.selo ? <div style={{position: 'absolute', left: 0, right: 0, top: topoNome + 180, textAlign: 'center', fontFamily: MONT, fontWeight: 500, fontSize: 32, color: 'rgba(255,255,255,.8)',
      letterSpacing: 4, ...ent(a + 1.85)}}>{cfg.selo}</div> : null}
    {cfg.cta_valor ? <div style={{position: 'absolute', left: 0, right: 0, top: topoNome + 290, display: 'flex', justifyContent: 'center', ...ent(a + 2.2)}}>
      <div style={{background: '#22c55e', borderRadius: 999, padding: '26px 56px', textAlign: 'center', boxShadow: '0 16px 50px rgba(34,197,94,.45)', transform: `scale(${pulso})`}}>
        <div style={{fontFamily: MONT, fontWeight: 700, fontSize: 30, color: '#eafff1', letterSpacing: 2, textTransform: 'uppercase'}}>{cfg.cta_rotulo || 'Chame no WhatsApp'}</div>
        <div style={{fontFamily: MONT, fontWeight: 900, fontSize: 64, color: '#fff'}}>{cfg.cta_valor}</div>
      </div>
    </div> : null}
    {p.temLogo ? <div style={{position: 'absolute', left: 0, right: 0, top: topoNome + 560, display: 'flex', justifyContent: 'center', ...ent(a + 2.7)}}>
      <div style={{background: '#fff', borderRadius: 28, padding: '22px 40px', boxShadow: '0 14px 40px rgba(0,0,0,.4)'}}>
        <Img src={staticFile('assets/logo.png')} style={{height: 170, display: 'block'}} />
      </div>
    </div> : null}
  </AbsoluteFill>;
};

// ---------------------------------------------------------------- filme
export const Diretor: React.FC<PropsDiretor> = (p) => {
  const t = useT();
  const frame = useCurrentFrame();
  const cor = (p.letra && p.letra.cor) || p.cfg.cor_destaque || '#f3c46b';
  usarLetra(p.letra, cor);
  const porId: Record<string, Midia> = {};
  p.midias.forEach((m) => { porId[m.id] = m; });
  if (p.fala) porId.fala = {id: 'fala', src: p.fala, tipo: 'video'};
  const m = (id?: string) => (id ? porId[id] : undefined);
  const quente = p.clima !== 'frio';
  const silencio = p.cenas.filter((c) => c.tipo === 'silencio');
  const ultimaMidia = [...p.cenas].reverse().map((c) => m(c.midia || (c.midias || [])[0])).find((x) => x && x.tipo === 'foto');
  return <AbsoluteFill style={{background: '#000', textShadow: SOMBRA_SUAVE}}>
    {p.cenas.map((c, i) => {
      const C = CENAS[c.tipo] || Foto;
      const frio = c.tipo === 'batida' || p.clima === 'frio';
      return <React.Fragment key={i}>
        <C c={c} m={m} i={i} cor={cor} frio={frio} fala={p.fala} />
        <Emoji c={c} i={i} />
        {c.luz ? <Luz em={c.de - .25} dur={.9} x={i % 2 ? '15%' : '85%'} y={i % 2 ? '85%' : '12%'} /> : null}
      </React.Fragment>;
    })}
    {quente ? <Polen de={(p.cenas.find((c) => c.tipo !== 'batida' && c.tipo !== 'silencio') || {de: 0}).de + .3} ate={p.finalEm + .2} z={1450} /> : null}
    {/* faixa escura embaixo para a legenda ler bem */}
    {t < p.finalEm ? <AbsoluteFill style={{zIndex: 1650, pointerEvents: 'none', background: 'linear-gradient(180deg, rgba(0,0,0,0) 62%, rgba(0,0,0,.5) 88%, rgba(0,0,0,.6) 100%)'}} /> : null}
    <Legenda grupos={p.grupos} ate={p.finalEm} cor={cor} esconder={(x) => silencio.some((c) => x >= c.de && x < c.ate)} />
    <Final p={p} fundo={ultimaMidia} cor={cor} />
    <AbsoluteFill style={{zIndex: 2900, pointerEvents: 'none', background: 'radial-gradient(ellipse at 50% 45%, rgba(0,0,0,0) 55%, rgba(0,0,0,.45) 100%)'}} />
    <AbsoluteFill style={{zIndex: 2901, opacity: .18, mixBlendMode: 'overlay'}}>
      <svg width="1080" height="1920"><filter id="gr"><feTurbulence type="fractalNoise" baseFrequency=".8" numOctaves="2" seed={frame % 14} /></filter>
        <rect width="1080" height="1920" filter="url(#gr)" /></svg>
    </AbsoluteFill>
    {t > p.total - .5 ? <AbsoluteFill style={{zIndex: 3000, background: '#000', opacity: tw(t, p.total - .5, .5, 0, 1)}} /> : null}
    {p.semAudio ? null : <><Audio src={staticFile('assets/voz.wav')} /><Audio src={staticFile('assets/trilha-baixa.wav')} /></>}
  </AbsoluteFill>;
};
