// Motor do Estúdio em Remotion. Recebe tudo pronto do estudio.py (props.json) e só desenha.
import React from 'react';
import {AbsoluteFill, Audio, Easing, Img, OffthreadVideo, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {loadFont as montserrat} from '@remotion/google-fonts/Montserrat';
import {loadFont as archivo} from '@remotion/google-fonts/ArchivoBlack';
import {loadFont as playfair} from '@remotion/google-fonts/PlayfairDisplay';
import {loadFont as poppins} from '@remotion/google-fonts/Poppins';
import {loadFont as inter} from '@remotion/google-fonts/Inter';
import {loadFont as oswald} from '@remotion/google-fonts/Oswald';

const op = {subsets: ['latin', 'latin-ext']} as const;
montserrat('normal', {weights: ['600', '700', '800'], ...op});
archivo('normal', {weights: ['400'], ...op});
playfair('normal', {weights: ['700'], ...op});
playfair('italic', {weights: ['700'], ...op});
poppins('normal', {weights: ['600', '700'], ...op});
inter('normal', {weights: ['400', '700'], ...op});
oswald('normal', {weights: ['700'], ...op});

// ---------------------------------------------------------------- tipos (vêm do estudio.py)
type Palavra = {text: string; start: number; end: number};
type Grupo = {st: number; en: number; words: Palavra[]};
type Foto = {modo: 'cheia' | 'cartao'; src: string; fundo?: string; alt?: number; larg?: number};
type Cartao = {t: number; d?: number; titulo?: string; texto: string};
type Estilo = {nome: string; fonte: string; peso: number; tam: number; maius: boolean; leg: string; zoom: number; trans: string; tdur: number;
  colagem: boolean; cartao: string; fundo: string; sombra: number; vinheta: boolean};
type Cfg = {nome: string; selo?: string; cor_marca: string; cor_escura: string; cor_destaque: string; fundo_final: string; cta_rotulo: string; cta_valor: string};
export type Props = {cfg: Cfg; E: Estilo; total: number; durVoz: number; fotos: Foto[]; video: string | null; cuts: number[]; grupos: Grupo[];
  cartoes: Cartao[]; temLogo: boolean; cartaoLogo: string | null; frase: string; final: number; semAudio?: boolean;
  efeitos?: {transicao?: string; camera?: string; texto?: string; destaque?: string; fundo?: string[]}};
// duração de cada transição da galeria
const TDUR: Record<string, number> = {luz: .7, chicote: .3, zoom: .45, cortina: .5, flash: .35, suave: .8};

// ---------------------------------------------------------------- tempo e curvas
const EZ = {
  linear: (x: number) => x,
  p1out: Easing.out(Easing.sin), p2out: Easing.out(Easing.quad), p2in: Easing.in(Easing.quad), p3out: Easing.out(Easing.cubic),
  p4out: Easing.out(Easing.poly(4)), sineIO: Easing.inOut(Easing.sin), back: (s: number) => Easing.out(Easing.back(s)),
};
// valor de uma animação que começa em t0, dura d, vai de a até b
const tw = (t: number, t0: number, d: number, a: number, b: number, ez: (x: number) => number = EZ.linear) => {
  if (d <= 0) return t >= t0 ? b : a;
  const k = Math.min(1, Math.max(0, (t - t0) / d));
  return a + (b - a) * ez(k);
};
const dentro = (t: number, a: number, b: number) => t >= a && t < b;
const FS = (f: string) => `"${f}", sans-serif`;
const useT = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  return frame / fps;
};

// ---------------------------------------------------------------- fundo: fotos, vídeo ou animado
const SOMBRA = (s: number) => `linear-gradient(180deg,rgba(0,0,0,.25) 0%,rgba(0,0,0,0) 28%,rgba(0,0,0,0) 45%,rgba(0,0,0,${s}) 75%,rgba(0,0,0,.3) 100%)`;
const cheia: React.CSSProperties = {position: 'absolute', left: -81, top: -144, width: 1242, height: 2208, objectFit: 'cover'};

const FundoAnimado: React.FC<{E: Estilo; cfg: Cfg; dur: number}> = ({E, cfg, dur}) => {
  const t = useT();
  const {cor_marca: m, cor_escura: e, cor_destaque: d} = cfg;
  const k = Math.min(1, t / dur);
  if (E.fundo === 'seda')
    return <AbsoluteFill style={{background: `linear-gradient(160deg,${e} 0%,#000 100%)`}}>
      {[520, 980, 1440].map((y, i) => <div key={i} style={{position: 'absolute', left: -200, top: y, width: 1480, height: 2, opacity: .55 * k,
        background: `linear-gradient(90deg,transparent,${d},transparent)`, transform: `translateX(${-300 + 600 * EZ.sineIO(k)}px)`}} />)}
    </AbsoluteFill>;
  if (E.fundo === 'grade')
    return <AbsoluteFill style={{background: e}}>
      <div style={{position: 'absolute', left: -120, top: -120, width: 1320, height: 2160, transform: `translate(${90 * k}px,${90 * k}px)`,
        backgroundImage: 'linear-gradient(rgba(255,255,255,.07) 2px,transparent 2px),linear-gradient(90deg,rgba(255,255,255,.07) 2px,transparent 2px)', backgroundSize: '90px 90px'}} />
      <div style={{position: 'absolute', left: 640, top: 240, width: 520, height: 520, borderRadius: '50%', opacity: .6,
        background: `radial-gradient(circle,${m} 0%,transparent 70%)`, transform: `translate(${-420 * EZ.sineIO(k)}px,${900 * EZ.sineIO(k)}px) scale(${1 + .4 * k})`}} />
    </AbsoluteFill>;
  if (E.fundo === 'preto')
    return <AbsoluteFill style={{background: '#050505'}}>
      <div style={{position: 'absolute', left: 290, top: 560, width: 500, height: 500, borderRadius: '50%', border: '2px solid rgba(255,255,255,.35)',
        opacity: .2 + .4 * EZ.sineIO(k), transform: `scale(${.8 + .45 * EZ.sineIO(k)})`}} />
    </AbsoluteFill>;
  if (E.fundo === 'papel')
    return <AbsoluteFill style={{background: '#efe6d4', backgroundImage: 'radial-gradient(rgba(0,0,0,.05) 1px,transparent 1px)', backgroundSize: '7px 7px'}}>
      {([[-80, 140, 520, 340, m, -6], [620, 620, 520, 420, d, 5], [40, 1380, 640, 380, e, -3]] as const).map(([x, y, w, h, c, r], i) =>
        <div key={i} style={{position: 'absolute', left: x, top: y, width: w, height: h, background: c, opacity: .9, boxShadow: '0 8px 20px rgba(0,0,0,.12)',
          transform: `translateY(${[-40, 50, -30][i] * EZ.sineIO(k)}px) rotate(${r + (-r * 1.5) * EZ.sineIO(k)}deg)`}} />)}
    </AbsoluteFill>;
  // bolhas (clássico) e bolhas-rápidas (impacto)
  const vel = E.fundo === 'bolhas-rapidas' ? 2.2 : 1;
  const onda = (_i: number) => (1 - Math.cos(Math.PI * (t * vel) / dur)) / 2;  // vai e volta, suave
  return <AbsoluteFill style={{background: `radial-gradient(120% 80% at 50% 30%, ${m} 0%, ${e} 65%)`}}>
    {([[-200, 200, 700, m], [600, 900, 800, d], [100, 1400, 600, '#ffffff']] as const).map(([x, y, s, c], i) => {
      const q = onda(i);
      return <div key={i} style={{position: 'absolute', left: x, top: y, width: s, height: s, borderRadius: '50%', opacity: .35,
        background: `radial-gradient(circle,${c} 0%,transparent 70%)`,
        transform: `translate(${[160, -180, 120][i] * q}px,${[200, -160, -220][i] * q}px) scale(${1 + ([.3, -.15, .2][i]) * q})`}} />;
    })}
  </AbsoluteFill>;
};

const Fundo: React.FC<Props> = (p) => {
  const t = useT();
  const {E, fotos, cuts, video} = p;
  const TR = p.efeitos?.transicao, CAM = p.efeitos?.camera || 'kenburns';
  const dur = p.durVoz + 0.3;
  if (video) return <AbsoluteFill style={{zIndex: 0, isolation: 'isolate'}}>
    <OffthreadVideo src={staticFile(video)} muted style={{width: 1080, height: 1920, objectFit: 'cover'}} />
    <AbsoluteFill style={{background: SOMBRA(E.sombra)}} />
  </AbsoluteFill>;
  if (!fotos.length) return <AbsoluteFill style={{zIndex: 0, isolation: 'isolate'}}><FundoAnimado E={E} cfg={p.cfg} dur={dur} /></AbsoluteFill>;
  const camadas = cuts.map((t0, i) => {
    const fim = i + 1 < cuts.length ? cuts[i + 1] + (TR ? TDUR[TR] || .3 : E.trans === 'fade' ? E.tdur : 0.2) : dur;
    if (!dentro(t, t0, fim)) return null;
    const d = fim - t0;
    const f = fotos[i % fotos.length];
    let estiloCena: React.CSSProperties = {};
    if (i && E.trans === 'fade') estiloCena = {opacity: tw(t, t0, E.tdur, 0, 1, EZ.p1out)};
    if (i && E.trans === 'deslize') estiloCena = {transform: `translateX(${tw(t, t0, E.tdur, 100, 0, EZ.p3out)}%)`};
    if (i && TR) {
      if (TR === 'luz') estiloCena = {opacity: tw(t, t0 + .15, .45, 0, 1, EZ.sineIO)};
      else if (TR === 'suave') estiloCena = {opacity: tw(t, t0, .8, 0, 1, EZ.sineIO)};
      else if (TR === 'chicote') estiloCena = {transform: `translateX(${tw(t, t0, .3, 100, 0, EZ.p4out)}%)`, filter: `blur(${tw(t, t0, .3, 40, 0)}px)`};
      else if (TR === 'zoom') estiloCena = {transform: `scale(${tw(t, t0, .45, 1.8, 1, EZ.p3out)})`, opacity: tw(t, t0, .25, 0, 1), filter: `blur(${tw(t, t0, .45, 24, 0)}px)`};
      else if (TR === 'cortina') { const X = 150 * tw(t, t0, .5, 0, 1, EZ.p3out); estiloCena = {clipPath: `polygon(0% 0%, ${X}% 0%, ${X - 50}% 100%, 0% 100%)`}; }
      else estiloCena = {};
    }
    if (E.colagem) {
      const larg = f.larg || 860, alt = f.alt || 600, rot = [-4, 3.5, -2.5, 4.5][i % 4];
      const x = tw(t, t0, E.tdur, i % 2 ? 900 : -900, 0, EZ.p3out), r = tw(t, t0, E.tdur, rot * 3, rot, EZ.p3out);
      const s = tw(t, t0 + E.tdur, Math.max(.1, d - E.tdur), 1, 1.04);
      return <AbsoluteFill key={i} style={{zIndex: i + 10}}>
        <div style={{position: 'absolute', left: 110 + (i % 2) * 20, top: 290 + Math.max(0, (700 - alt) / 2), width: larg, height: alt + 92,
          background: '#fff', padding: '22px 22px 70px', boxShadow: '0 22px 50px rgba(0,0,0,.28)', transform: `translateX(${x}px) rotate(${r}deg) scale(${s})`}}>
          <Img src={staticFile(f.src)} style={{display: 'block', width: '100%', height: '100%', objectFit: 'cover'}} />
          <div style={{position: 'absolute', width: 180, height: 46, background: 'rgba(255,236,150,.85)', top: -22, left: '50%', marginLeft: -90, transform: 'rotate(-4deg)'}} />
        </div>
      </AbsoluteFill>;
    }
    if (f.modo === 'cheia') {
      let transf = '';
      const flashOn = TR ? TR === 'flash' : E.trans === 'flash';
      if (CAM === 'pan') transf = `scale(1.12) translateX(${tw(t, t0, d, i % 2 ? -5 : 5, i % 2 ? 5 : -5)}%)`;
      else if (CAM === 'respiro') transf = `scale(${tw(t, t0, d, E.zoom + .14, 1, EZ.sineIO)})`;
      else if (flashOn && i) {
        const s = t < t0 + .35 ? tw(t, t0, .35, E.zoom + .08, 1, EZ.p3out) : tw(t, t0 + .35, Math.max(.1, d - .35), 1, E.zoom);
        transf = `scale(${s})`;
      } else transf = `scale(${tw(t, t0, d, 1, E.zoom)}) translateX(${tw(t, t0, d, i % 2 ? -1.5 : 1.5, 0)}%)`;
      return <AbsoluteFill key={i} style={{zIndex: i + 10, overflow: 'hidden', ...estiloCena}}>
        <Img src={staticFile(f.src)} style={{...cheia, transform: transf}} />
        <AbsoluteFill style={{background: SOMBRA(E.sombra)}} />
      </AbsoluteFill>;
    }
    const top = 300 + Math.max(0, (640 - (f.alt || 600)) / 2);
    return <AbsoluteFill key={i} style={{zIndex: i + 10, overflow: 'hidden', ...estiloCena}}>
      <Img src={staticFile(f.fundo!)} style={{...cheia, transform: `scale(${tw(t, t0, d, 1.05, E.zoom + .03)})`}} />
      <div style={{position: 'absolute', left: 70, width: 940, top, height: f.alt, borderRadius: 28, overflow: 'hidden', boxShadow: '0 30px 80px rgba(0,0,0,.45)',
        border: '6px solid rgba(255,255,255,.92)', transform: `translateY(${tw(t, t0 + .05, .55, 70, 0, EZ.p3out)}px) scale(${tw(t, t0 + .05, .55, .94, 1, EZ.p3out)})`}}>
        <Img src={staticFile(f.src)} style={{display: 'block', width: '100%', height: '100%', objectFit: 'cover'}} />
      </div>
    </AbsoluteFill>;
  });
  const flash = (TR ? TR === 'flash' : E.trans === 'flash') ? cuts.slice(1).map((c) => dentro(t, c, c + .18) ? tw(t, c, .18, .75, 0, EZ.p2out) : 0).reduce((a, b) => Math.max(a, b), 0) : 0;
  return <AbsoluteFill style={{background: E.colagem ? undefined : p.cfg.cor_escura, zIndex: 0, isolation: 'isolate'}}>
    {E.colagem ? <FundoAnimado E={E} cfg={p.cfg} dur={dur} /> : null}
    {camadas}
    {flash > 0 ? <AbsoluteFill style={{background: '#fff', opacity: flash, zIndex: 500}} /> : null}
    {TR === 'luz' ? cuts.slice(1).filter((c) => dentro(t, c, c + .7)).map((c) => {
      const o = Math.sin(Math.PI * (t - c) / .7);
      return <AbsoluteFill key={c} style={{zIndex: 500, opacity: o, mixBlendMode: 'screen',
        background: 'radial-gradient(circle at 88% 8%, rgba(255,236,190,1) 0%, rgba(255,160,70,.85) 28%, rgba(255,110,40,.35) 55%, rgba(255,90,30,0) 80%)'}} />;
    }) : null}
    {E.vinheta ? <AbsoluteFill style={{background: 'radial-gradient(ellipse at center,transparent 50%,rgba(0,0,0,.55) 100%)', zIndex: 600}} /> : null}
  </AbsoluteFill>;
};

// ---------------------------------------------------------------- legendas
const Legendas: React.FC<Props> = ({grupos, cfg, E}) => {
  const t = useT();
  const {cor_destaque: d, cor_marca: m, cor_escura: e} = cfg;
  const g = grupos.findIndex((x) => dentro(t, x.st, x.en));
  if (g < 0) return null;
  const {st, en, words} = grupos[g];
  const sombra = '0 4px 18px rgba(0,0,0,.75), 0 2px 4px rgba(0,0,0,.6)';
  const base: React.CSSProperties = {maxWidth: 880, textAlign: 'center', fontFamily: FS(E.fonte), fontWeight: E.peso, fontSize: E.tam, lineHeight: 1.14,
    textTransform: E.maius ? 'uppercase' : 'none', color: '#fff', textShadow: sombra};
  const tipo: Record<string, React.CSSProperties> = {
    suave: {textShadow: '0 2px 10px rgba(0,0,0,.8)'},
    caixa: {color: e, textShadow: 'none', background: '#fff', padding: '14px 26px 18px', borderRadius: 22, boxShadow: '0 14px 40px rgba(0,0,0,.35)'},
    marcador: {color: '#111', textShadow: 'none', background: d, padding: '8px 26px 12px', boxShadow: '6px 8px 0 rgba(0,0,0,.85)'},
  };
  let opacity = t < en - .12 ? tw(t, st, .18, 0, 1, EZ.p2out) : tw(t, en - .12, .12, 1, 0, EZ.p2in);
  let transform = `translateY(${tw(t, st, .18, 18, 0, EZ.p2out)}px)`;
  if (E.leg === 'marcador') transform = `rotate(${tw(t, st, .22, -5, g % 2 ? -1.5 : 1.2, EZ.back(2))}deg) scale(${tw(t, st, .22, .85, 1, EZ.back(2))})`;
  return <AbsoluteFill style={{zIndex: 10}}>
    <div style={{position: 'absolute', left: 0, width: 1080, top: 1010, height: 230, display: 'flex', alignItems: 'flex-end', justifyContent: 'center'}}>
      <div style={{...base, ...(tipo[E.leg] || {}), opacity, transform}}>
        {words.map((w, k) => {
          const s: React.CSSProperties = {display: 'inline-block', marginRight: '0.25em', borderRadius: 12};
          const ativa = t >= w.start;
          if (E.leg === 'karaoke') s.color = ativa ? d : '#fff';
          if (E.leg === 'pop') {
            s.color = ativa ? d : '#fff';
            s.transform = `scale(${t < w.start + .1 ? tw(t, w.start, .1, 1, 1.18, EZ.p2out) : tw(t, w.start + .1, .14, 1.18, 1, EZ.p2in)})`;
          }
          if (E.leg === 'revela' || E.leg === 'suave') {
            const t0 = Math.max(st, w.start - .05);
            s.opacity = tw(t, t0, Math.max(.04, Math.min(E.leg === 'revela' ? .25 : .15, en - .13 - t0)), .18, 1, EZ.p1out);
          }
          if (E.leg === 'caixa' && dentro(t, w.start, Math.max(w.start + .1, w.end))) {
            s.background = m; s.color = '#fff'; s.padding = '0 6px';
          }
          return <span key={k} style={s}>{w.text}</span>;
        })}
      </div>
    </div>
  </AbsoluteFill>;
};

// ---------------------------------------------------------------- cartões de destaque
const Cartoes: React.FC<Props> = ({cartoes, cfg, E, efeitos}) => {
  const t = useT();
  const {cor_destaque: d, cor_marca: m, cor_escura: e} = cfg;
  const i = cartoes.findIndex((c) => dentro(t, c.t, c.t + (c.d || 2.4)));
  if (i < 0) return null;
  const c = cartoes[i], t0 = c.t, dd = c.d || 2.4, f = FS(E.fonte);
  const sai = tw(t, t0 + dd - .15, .15, 1, 0, EZ.p2in);
  const V: Record<string, {caixa: React.CSSProperties; tit: React.CSSProperties; txt: React.CSSProperties}> = {
    branco: {caixa: {maxWidth: 900, padding: '26px 44px 30px', borderRadius: 30, background: '#fff', boxShadow: '0 24px 60px rgba(0,0,0,.35)', textAlign: 'center'},
      tit: {fontSize: 40, fontWeight: 700, color: m, textTransform: 'uppercase', letterSpacing: '.04em'}, txt: {fontSize: 72, fontWeight: 800, color: e, lineHeight: 1.08}},
    destaque: {caixa: {maxWidth: 940, padding: '22px 48px 28px', background: d, boxShadow: '10px 12px 0 #000', textAlign: 'center', textTransform: 'uppercase'},
      tit: {fontSize: 38, color: '#111', letterSpacing: '.05em'}, txt: {fontSize: 84, color: '#111', lineHeight: 1.02}},
    fino: {caixa: {maxWidth: 880, padding: '28px 50px 32px', background: 'rgba(0,0,0,.45)', border: `2px solid ${d}`, textAlign: 'center'},
      tit: {fontFamily: FS('Montserrat'), fontSize: 30, fontWeight: 600, color: d, textTransform: 'uppercase', letterSpacing: '.32em'},
      txt: {fontSize: 70, fontWeight: 700, color: '#fff', lineHeight: 1.1, marginTop: 8}},
    numerado: {caixa: {maxWidth: 920, display: 'flex', alignItems: 'center', gap: 28, padding: '24px 40px 26px 26px', borderRadius: 26, background: '#fff',
      borderLeft: `16px solid ${m}`, boxShadow: '0 24px 60px rgba(0,0,0,.35)'}, tit: {fontSize: 34, fontWeight: 600, color: m}, txt: {fontSize: 64, fontWeight: 700, color: e, lineHeight: 1.08}},
    linha: {caixa: {maxWidth: 880, padding: '34px 14px 26px', borderTop: '3px solid #fff', borderBottom: '3px solid #fff', textAlign: 'center'},
      tit: {fontSize: 30, fontWeight: 400, color: '#fff', letterSpacing: '.3em', textTransform: 'uppercase', opacity: .8}, txt: {fontSize: 78, fontWeight: 700, color: '#fff', lineHeight: 1.08}},
    'post-it': {caixa: {maxWidth: 760, padding: '40px 46px 46px', background: d, boxShadow: '0 18px 40px rgba(0,0,0,.25)', textAlign: 'center', textTransform: 'uppercase', position: 'relative'},
      tit: {fontSize: 36, color: '#333', letterSpacing: '.04em'}, txt: {fontSize: 78, color: '#111', lineHeight: 1.02}},
  };
  const v = V[E.cartao] || V.branco;
  let transform = '', opacity = 1;
  if (E.cartao === 'destaque' || E.cartao === 'post-it') {
    const rot = i % 2 === 0 ? -3 : 2.5;
    transform = `scale(${tw(t, t0, .32, .5, 1, EZ.back(2.2))}) rotate(${tw(t, t0, .32, rot * 4, rot, EZ.back(2.2))}deg)`; opacity = tw(t, t0, .32, 0, 1);
  } else if (E.cartao === 'fino' || E.cartao === 'linha') {
    transform = `translateY(${tw(t, t0, .5, 24, 0, EZ.p2out)}px)`; opacity = tw(t, t0, .5, 0, 1, EZ.p2out);
  } else if (E.cartao === 'numerado') {
    transform = `translateX(${tw(t, t0, .4, -120, 0, EZ.p3out)}px)`; opacity = tw(t, t0, .4, 0, 1, EZ.p3out);
  } else {
    transform = `translateY(${tw(t, t0, .35, -20, 0, EZ.back(1.8))}px) scale(${tw(t, t0, .35, .7, 1, EZ.back(1.8))})`; opacity = tw(t, t0, .35, 0, 1);
  }
  const TX = efeitos?.texto, DS = efeitos?.destaque;
  if (TX === 'flip3d') { transform = `perspective(1200px) rotateX(${tw(t, t0, .55, -95, 0, EZ.back(1.4))}deg)`; opacity = tw(t, t0, .15, 0, 1); }
  if (TX === 'mascara' || TX === 'digitar') { transform = ''; opacity = tw(t, t0, .2, 0, 1); }
  let texto: React.ReactNode = c.texto;
  if (TX === 'digitar') {
    const n = Math.floor(c.texto.length * tw(t, t0 + .15, Math.min(.9, c.texto.length * .05), 0, 1));
    texto = <>{c.texto.slice(0, n)}<span style={{opacity: Math.floor(t * 3) % 2 ? 0 : 1}}>|</span></>;
  }
  const risco = DS === 'risco' ? <div style={{position: 'absolute', left: -8, right: 'auto', bottom: '2%', height: '55%', width: `calc(${tw(t, t0 + .4, .45, 0, 100, EZ.p3out)}% + 16px)`,
    background: d, opacity: .85, zIndex: -1, borderRadius: 8}} /> : null;
  const linhaTxt = <div style={{...v.txt, position: 'relative', isolation: 'isolate'}}>{risco}{texto}</div>;
  const mascara = (el: React.ReactNode, atraso: number) => TX === 'mascara'
    ? <div style={{overflow: 'hidden'}}><div style={{transform: `translateY(${tw(t, t0 + atraso, .45, 110, 0, EZ.p3out)}%)`}}>{el}</div></div> : el;
  const miolo = <>{c.titulo ? mascara(<div style={v.tit}>{c.titulo}</div>, 0) : null}{mascara(linhaTxt, .08)}</>;
  return <AbsoluteFill style={{zIndex: 5}}>
    <div style={{position: 'absolute', left: 0, width: 1080, top: 330, display: 'flex', justifyContent: 'center'}}>
      <div style={{...v.caixa, fontFamily: f, transform, opacity: opacity * sai}}>
        {E.cartao === 'post-it' ? <div style={{position: 'absolute', width: 200, height: 48, background: 'rgba(255,255,255,.65)', top: -24, left: '50%', marginLeft: -100, transform: 'rotate(3deg)'}} /> : null}
        {E.cartao === 'numerado' ? <><div style={{flex: '0 0 96px', height: 96, borderRadius: '50%', background: m, color: '#fff', fontSize: 54, fontWeight: 700,
          display: 'flex', alignItems: 'center', justifyContent: 'center'}}>{i + 1}</div><div>{miolo}</div></> : miolo}
      </div>
    </div>
  </AbsoluteFill>;
};

// ---------------------------------------------------------------- assinatura e encerramento
const Assinatura: React.FC<Props> = ({cfg}) => {
  const t = useT();
  if (!dentro(t, .3, 3.7)) return null;
  const o = t < 3.5 ? tw(t, .3, .3, 0, 1, EZ.p2out) : tw(t, 3.5, .2, 1, 0);
  return <div style={{position: 'absolute', left: 0, width: 1080, top: 1268, display: 'flex', justifyContent: 'center', zIndex: 3}}>
    <div style={{padding: '10px 28px 12px', borderRadius: 999, background: cfg.cor_escura + 'cc', color: '#fff', fontFamily: FS('Montserrat'), fontWeight: 700, fontSize: 30,
      opacity: o, transform: `translateY(${tw(t, .3, .3, 20, 0, EZ.p2out)}px)`}}>{cfg.nome}{cfg.selo ? ` · ${cfg.selo}` : ''}</div>
  </div>;
};

const Final: React.FC<Props> = ({cfg, temLogo, cartaoLogo, frase, durVoz}) => {
  const t = useT() - durVoz;
  if (t < 0) return null;
  const claro = ['#f4f7f6', '#ffffff', '#fff', '#f4f6fb'].includes(cfg.fundo_final.toLowerCase());
  const corTxt = claro ? cfg.cor_escura : '#ffffff';
  const logoAnim: React.CSSProperties = {opacity: tw(t, 0, .4, 0, 1), transform: `scale(${tw(t, 0, .4, .85, 1, EZ.back(1.6))})`};
  return <AbsoluteFill style={{background: cfg.fundo_final, zIndex: 20}}>
    <div style={{position: 'absolute', left: 240, top: 320, width: 600, height: 470, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
      {temLogo
        ? <Img src={staticFile('assets/logo.png')} style={{maxWidth: 600, maxHeight: 470, objectFit: 'contain', boxSizing: 'border-box', ...logoAnim,
            ...(cartaoLogo ? {background: cartaoLogo, borderRadius: 40, padding: '44px 52px', boxShadow: '0 18px 50px rgba(0,0,0,.28)'} : {})}} />
        : <div style={{fontFamily: FS('Montserrat'), fontWeight: 800, fontSize: 64, textAlign: 'center', color: corTxt, ...logoAnim}}>{cfg.nome}</div>}
    </div>
    <div style={{position: 'absolute', left: 90, width: 900, top: 840, textAlign: 'center', fontFamily: FS('Montserrat'), fontWeight: 800, fontSize: 58, lineHeight: 1.12,
      color: corTxt, opacity: tw(t, .2, .3, 0, 1, EZ.p3out), transform: `translateY(${tw(t, .2, .3, 26, 0, EZ.p3out)}px)`}}>{frase}</div>
    <div style={{position: 'absolute', left: 0, width: 1080, top: 1070, display: 'flex', justifyContent: 'center'}}>
      <div style={{display: 'flex', flexDirection: 'column', alignItems: 'center', padding: '16px 64px 20px', borderRadius: 999, background: '#1fae54', color: '#fff',
        fontFamily: FS('Montserrat'), boxShadow: '0 18px 40px rgba(0,0,0,.25)', opacity: tw(t, .6, .35, 0, 1), transform: `scale(${tw(t, .6, .35, .6, 1, EZ.back(2))})`}}>
        <small style={{fontSize: 34, fontWeight: 600}}>{cfg.cta_rotulo}</small><b style={{fontSize: 56, fontWeight: 800}}>{cfg.cta_valor}</b>
      </div>
    </div>
  </AbsoluteFill>;
};

// ---------------------------------------------------------------- camadas de fundo da galeria
const ruido = (n: number) => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
const Camadas: React.FC<Props> = ({efeitos, cfg}) => {
  const t = useT();
  const frame = useCurrentFrame();
  const fs = efeitos?.fundo || [];
  return <>
    {fs.includes('particulas') ? <AbsoluteFill style={{zIndex: 7}}>{Array.from({length: 40}, (_, i) => {
      const x = ruido(i) * 1080, v = 40 + ruido(i + 50) * 90, tam = 9 + ruido(i + 90) * 18;
      const y = ((ruido(i + 20) * 2100 - v * t) % 2100 + 2100) % 2100 - 90;
      return <div key={i} style={{position: 'absolute', left: x + Math.sin(t * .8 + i) * 18, top: y, width: tam, height: tam, borderRadius: '50%',
        background: cfg.cor_destaque, opacity: .35 + ruido(i + 7) * .4, boxShadow: `0 0 ${tam * 2}px ${cfg.cor_destaque}`}} />;
    })}</AbsoluteFill> : null}
    {fs.includes('cinema') ? <AbsoluteFill style={{zIndex: 8}}>
      <div style={{position: 'absolute', left: 0, top: 0, width: 1080, height: tw(t, 0, .6, 0, 150, EZ.p3out), background: '#000'}} />
      <div style={{position: 'absolute', left: 0, bottom: 0, width: 1080, height: tw(t, 0, .6, 0, 150, EZ.p3out), background: '#000'}} />
    </AbsoluteFill> : null}
    {fs.includes('grao') ? <AbsoluteFill style={{zIndex: 9, opacity: .32, mixBlendMode: 'overlay'}}>
      <svg width="1080" height="1920"><filter id="gr"><feTurbulence type="fractalNoise" baseFrequency=".85" numOctaves="2" seed={frame % 12} /></filter>
        <rect width="1080" height="1920" filter="url(#gr)" /></svg>
    </AbsoluteFill> : null}
  </>;
};

// ---------------------------------------------------------------- vídeo inteiro
export const Estudio: React.FC<Props> = (p) => {
  const t = useT();
  return <AbsoluteFill style={{background: p.cfg.cor_escura, fontFamily: FS('Montserrat'), textShadow: '0 2px 12px rgba(0,0,0,.45), 0 1px 3px rgba(0,0,0,.3)'}}>
    {t < p.durVoz + .3 ? <Fundo {...p} /> : null}
    {t < p.durVoz ? <><Assinatura {...p} /><Cartoes {...p} /><Legendas {...p} /></> : null}
    {t < p.durVoz + .3 ? <Camadas {...p} /> : null}
    <Final {...p} />
    {p.semAudio ? null : <><Audio src={staticFile('assets/voz.wav')} /><Audio src={staticFile('assets/trilha-baixa.wav')} /></>}
  </AbsoluteFill>;
};
