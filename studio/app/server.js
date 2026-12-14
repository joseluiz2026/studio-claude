// Studio Claude — painel em http://localhost:4787 (só Node.js, sem dependências)
// Roteiro (Claude) -> gravação no navegador -> fotos -> produção na fila (estudio.py) -> vídeo em PRONTOS.
const http = require('http');
const fs = require('fs');
const path = require('path');
const { spawn } = require('child_process');

const PORT = +process.env.PORTA || 4787;
const WIN = process.platform === 'win32';
// Python: o "configura o estúdio" grava o caminho em app/python.txt; senão py -3 (Windows) ou python3 (Mac/Linux)
const PYTHON = (() => { try { return fs.readFileSync(path.join(__dirname, 'python.txt'), 'utf8').trim(); } catch { return ''; } })() || (WIN ? 'py' : 'python3');
const py = (args, opt) => spawn(PYTHON, [...(PYTHON === 'py' ? ['-3'] : []), ...args], opt);
const BASE = path.resolve(__dirname, '..');
const AUDIO = ['.mp3', '.wav', '.m4a', '.ogg', '.opus', '.aac', '.webm', '.mp4', '.mov'];
const FOTO = ['.jpg', '.jpeg', '.png', '.webp'];
const VIDEO_CENA = ['.mp4', '.mov', '.webm', '.m4v'];   // vídeos curtos enviados como cenas (aba Fotos e vídeos)
const MED = path.join(__dirname, 'medicoes.json');

const json = (res, code, obj) => { res.writeHead(code, { 'Content-Type': 'application/json; charset=utf-8' }); res.end(JSON.stringify(obj)); };
const corpo = (req, limite = 200e6) => new Promise((ok, erro) => {
  const partes = []; let n = 0;
  req.on('data', c => { n += c.length; if (n > limite) { erro(new Error('arquivo grande demais')); req.destroy(); } else partes.push(c); });
  req.on('end', () => ok(Buffer.concat(partes))); req.on('error', erro);
});
const nomeSeguro = s => String(s || '').normalize('NFC').replace(/[\\/:*?"<>|]+/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 60);
// Estrutura: PROJETO\ (config, perfil, análise, MARCA)  >  CAMPANHA\ (VOZES, VIDEOS, FOTOS, INSTRUÇÃO, PRONTOS)  >  vídeo (mesmo nome em todos os arquivos)
const gerandoLegenda = new Set();
const SUBS = ['VOZES', 'VIDEOS', 'FOTOS', 'INSTRUÇÃO', 'PRONTOS'];
const ESTILOS = ['classico', 'impacto', 'elegante', 'explicativo', 'minimalista', 'colagem'];
const NAO_CAMPANHA = new Set([...SUBS, 'MARCA']);
const listarProjetos = () => fs.readdirSync(BASE).filter(d => fs.existsSync(path.join(BASE, d, 'config.json'))).sort();
const projetoOk = p => !!p && listarProjetos().includes(p);
const nomeCamp = c => nomeSeguro(c).toUpperCase() || 'GERAL';
const pastaCamp = (p, c) => path.join(BASE, p, nomeCamp(c));
const listarCampanhas = p => ls(path.join(BASE, p)).filter(d => !NAO_CAMPANHA.has(d) && fs.statSync(path.join(BASE, p, d)).isDirectory()).sort();
function criarCampanha(p, c) { const W = pastaCamp(p, c); SUBS.forEach(s => fs.mkdirSync(path.join(W, s), { recursive: true })); return nomeCamp(c); }
const lerTxt = f => { try { return fs.readFileSync(f, 'utf8'); } catch { return ''; } };
const lerJson = f => { try { return JSON.parse(fs.readFileSync(f, 'utf8')); } catch { return null; } };
const lerAnalise = p => lerJson(path.join(BASE, p, 'analise.json'));
// Skills certas para cada etapa (economia: só as necessárias; modelo Sonnet; nada de Bash/Write).
function skillsPara(projeto, objetivo) {
  return [];   // Studio Claude: o roteiro segue só as regras abaixo (as skills do autor original não vêm junto)
  const o = (objetivo || '').toLowerCase(), p = (projeto || '').toUpperCase();
  if (p.includes('MOLDAR')) return ['agente-mr'];
  if (p.includes('CORRETOR') && /vender|captar|whatsapp/.test(o)) return ['anuncio-imovel-br:anuncio-imovel-br', 'shot-director'];
  if (/lei|prazo|imposto|explicar/.test(o)) return ['video-explainer', 'shot-director'];
  return ['shot-director'];
}
const instrSkills = lista => !lista.length ? '' : `Antes de escrever, consulte com a ferramenta Skill: ${lista.join(', ')}. Use-as SÓ como referência de regras de escrita/roteiro: não execute fluxos delas, não crie arquivos, não rode comandos.`;
function claude(prompt, { ferramentas = false, skills = false, turnos = 1, prazo = 120000 } = {}) {
  const args = ['-p', '--model', 'sonnet', '--output-format', 'json', '--max-turns', String(turnos)];
  const tools = [...(ferramentas ? ['Read', 'Glob', 'Grep', 'WebFetch', 'WebSearch'] : []), ...(skills ? ['Skill'] : [])];
  if (tools.length) args.push('--allowedTools', tools.join(','));
  return new Promise((ok, erro) => {
    const p = spawn('claude', args, { cwd: __dirname, shell: true });
    let out = '', err = '';
    const t = setTimeout(() => { p.kill(); erro(new Error('o Claude demorou demais')); }, prazo);
    p.stdout.on('data', d => out += d); p.stderr.on('data', d => err += d);
    p.on('close', () => {
      clearTimeout(t);
      try { const r = JSON.parse(out); const txt = String(r.result || ''); ok(JSON.parse(txt.slice(txt.indexOf('{'), txt.lastIndexOf('}') + 1))); }
      catch (e) { erro(new Error('não entendi a resposta do Claude: ' + (err || out).slice(-300))); }
    });
    p.stdin.end(prompt);
  });
}
function ls(d) { try { return fs.readdirSync(d); } catch { return []; } }
const semExt = f => path.parse(f).name;
const lerCfg = p => lerJson(path.join(BASE, p, 'config.json')) || {};
const FORMATO_IDEIA = '{"tema":"tema do vídeo","objetivo":"objetivo","duracao":15|30|60,"gancho":"primeira frase falada, que prende nos 2 primeiros segundos","roteiro":"resumo do roteiro em 1 ou 2 frases (o que falar, em ordem)","porque":"por que esse vídeo funciona para esse público"}';

// ---------------------------------------------------------------- estimativa (aprende com as medições reais deste PC)
function estimar(videoS, fotos, modo) {
  const med = lerJson(MED) || [];
  const razoes = med.slice(-8).map(m => m.segundos / m.video_s);
  const razao = razoes.length ? razoes.reduce((a, b) => a + b, 0) / razoes.length : 6.5;
  let s = razao * videoS + 2 * (fotos || 0);
  if (modo === 'video') s *= 1.3;
  return { segundos: Math.round(s), base: `${med.length} medição(ões) neste PC, ~${razao.toFixed(1)} s por segundo de vídeo` };
}
const durPrevista = d => ({ 15: 15, 30: 30, 60: 60 }[d] || 30);

// ---------------------------------------------------------------- fila de produção
const fila = []; let atual = null; const status = {}; // chave "PROJ/CAMP/nome" -> {estado, msg, inicio, estimativa}
const chaveDe = x => `${x.projeto}/${x.campanha}/${x.nome}`;
function proximo() {
  if (atual || !fila.length) return;
  atual = fila.shift();
  const chave = chaveDe(atual);
  status[chave] = { ...status[chave], estado: 'produzindo', inicio: Date.now() };
  const t0 = Date.now(); let saida = '';
  const p = atual.editar   // ✏️ edição de um vídeo pronto: reeditar.py muda o plano e chama o estudio.py
    ? py([path.join(__dirname, 'reeditar.py'), atual.projeto, atual.campanha, atual.nome, ...(atual.editar === 'desfazer' ? ['--desfazer'] : ['--pedido=' + atual.editar])], { cwd: __dirname })
    : py([path.join(__dirname, 'estudio.py'), atual.projeto, atual.nome, '--campanha=' + atual.campanha], { cwd: __dirname });
  processo = p;
  p.stdout.on('data', d => saida += d); p.stderr.on('data', d => saida += d);
  p.on('close', () => {
    processo = null;
    if (atual.acordando) {   // foi parado pelo botão "Acordar": volta para o começo da fila e recomeça
      atual.acordando = false;
      if (atual.acordado <= 2) { fila.unshift(atual); status[chave] = { estado: 'na fila', estimativa: status[chave].estimativa, msg: 'reiniciado' }; }
      else status[chave] = { estado: 'erro', msg: 'Travou de novo mesmo depois de acordar 2 vezes. Chame o Claude para olhar este vídeo.' };
      atual = null; return proximo();
    }
    const pronto = path.join(pastaCamp(atual.projeto, atual.campanha), 'PRONTOS', atual.nome + '.mp4');
    const ok = fs.existsSync(pronto) && /PRONTO/.test(saida);
    const seg = Math.round((Date.now() - t0) / 1000);
    const erroEd = (/^ERRO: (.*)$/m.exec(saida) || [])[1];
    status[chave] = { estado: ok ? 'pronto' : 'erro', msg: erroEd || saida.trim().split('\n').slice(-3).join(' '), segundos: seg };
    if (atual.editar && !ok && fs.existsSync(pronto))   // edição recusada antes de mexer: o vídeo continua o mesmo
      status[chave] = { estado: 'pronto', msg: '✏️ Não editei: ' + (erroEd || 'tente de novo com outras palavras.'), segundos: seg };
    if (atual.editar && ok) status[chave].msg = '✏️ ' + ((/EDIÇÃO: (.*)$/m.exec(saida) || [])[1] || 'Edição feita.').replace(/^\[[^\]]*\]\s*/, '');
    if (ok) {
      const m = /\(([\d.]+)s de v/.exec(saida);
      const med = lerJson(MED) || [];
      if (m) { med.push({ video_s: +m[1], segundos: seg, fotos: atual.fotos, modo: atual.modo, quando: new Date().toISOString() }); fs.writeFileSync(MED, JSON.stringify(med, null, 1)); }
    }
    atual = null; proximo();
  });
}

// ---------------------------------------------------------------- acordar o sistema (produção travada)
let processo = null;
function matarArvore(pid) { try { if (WIN) spawn('taskkill', ['/T', '/F', '/PID', String(pid)]); else { spawn('pkill', ['-TERM', '-P', String(pid)]); process.kill(pid); } } catch {} }
function acordar(motivo) {
  if (atual && processo) {   // para o vídeo atual (e tudo que ele abriu) e recomeça do zero
    atual.acordado = (atual.acordado || 0) + 1; atual.acordando = true;
    console.log(`[acordar] ${motivo}: reiniciando ${chaveDe(atual)}`);
    matarArvore(processo.pid);
    return 'O vídeo que estava parado foi reiniciado. Ele volta a ser produzido em alguns segundos.';
  }
  // nada rodando por aqui: limpa produções "fantasmas" (de um painel fechado antes) e destrava a fila
  const ps = WIN ? spawn('powershell', ['-NoProfile', '-Command',
    "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*" + BASE.replace(/'/g, "''") + "*' -and ($_.CommandLine -like '*estudio.py*' -or $_.CommandLine -like '*render.mjs*') } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }"])
    : spawn('pkill', ['-f', 'estudio.py|render.mjs']);
  ps.on('error', () => {});
  atual = null; setTimeout(proximo, 1500);
  return fila.length ? 'Fila destravada: o próximo vídeo começa em instantes.' : 'Tudo certo: não havia nada travado. Se o vídeo sumiu da lista, clique em ↻ Refazer.';
}
// despertador automático: se um vídeo passar muito do tempo, acorda sozinho (no máximo 2 vezes)
setInterval(() => {
  if (!atual || !processo) return;
  const st = status[chaveDe(atual)] || {}, est = (st.estimativa && st.estimativa.segundos) || 0;
  const limite = Math.max(30 * 60, 3 * est) * 1000;
  if (Date.now() - (st.inicio || Date.now()) > limite) acordar('automático');
}, 30000);

// ---------------------------------------------------------------- vídeos de uma campanha
// ---------------------------------------------------------------- galeria de efeitos
const EFEITOS = (() => { try { return JSON.parse(fs.readFileSync(path.join(BASE, 'motor', 'efeitos.json'), 'utf8')); } catch { return []; } })();
const CATS = ['transicao', 'camera', 'texto', 'destaque', 'fundo'];
function efeitosTxt(e) {   // {transicao:'luz', fundo:['cinema','grao']} -> "EFEITOS: transicao=luz; fundo=cinema+grao"
  if (!e || typeof e !== 'object') return '';
  const ok = id => EFEITOS.some(x => x.id === id);
  const partes = CATS.map(c => [c, [].concat(e[c] || []).filter(ok)]).filter(([, v]) => v.length).map(([c, v]) => `${c}=${v.join('+')}`);
  return partes.length ? 'EFEITOS: ' + partes.join('; ') + '\n' : '';
}
function lerEfeitos(txt) {
  const e = {};
  txt.split(';').forEach(p => { const [c, v] = p.split('=').map(x => (x || '').trim()); if (CATS.includes(c) && v) e[c] = c === 'fundo' ? v.split('+') : v; });
  return e;
}

function videos(projeto, campanha) {
  const W = pastaCamp(projeto, campanha);
  const nomes = new Set();
  for (const sub of ['VOZES', 'VIDEOS', 'INSTRUÇÃO', 'PRONTOS']) ls(path.join(W, sub)).forEach(f => { if (!/^EXEMPLO/i.test(f) && !/\(antigo \d+\)/.test(f)) nomes.add(semExt(f)); });
  return [...nomes].sort().map(nome => {
    const voz = ls(path.join(W, 'VOZES')).find(f => semExt(f) === nome && AUDIO.includes(path.extname(f).toLowerCase()));
    const vid = ls(path.join(W, 'VIDEOS')).find(f => semExt(f) === nome);
    const fotos = ls(path.join(W, 'FOTOS', nome)).filter(f => FOTO.includes(path.extname(f).toLowerCase())).length;
    const pronto = fs.existsSync(path.join(W, 'PRONTOS', nome + '.mp4'));
    const instr = lerTxt(path.join(W, 'INSTRUÇÃO', nome + '.txt'));
    const dur = durPrevista((/DURAÇÃO:\s*(\d+)/i.exec(instr) || [])[1]);
    const modo = vid ? 'video' : fotos ? 'fotos' : 'fundo';
    const chave = chaveDe({ projeto, campanha, nome });
    const st = status[chave] || { estado: pronto ? 'pronto' : (voz || vid) ? 'pronto para produzir' : 'falta gravar' };
    const posFila = fila.findIndex(f => chaveDe(f) === chave);
    return { nome, voz: !!voz, video: !!vid, fotos, pronto, duracao: dur, modo, ...st, naFila: posFila >= 0 ? posFila + 1 : 0, estimativa: estimar(dur, fotos, modo),
      tema: (/TEMA:\s*(.*)/i.exec(instr) || [])[1] || '', modo: /MODO:\s*r[aá]pido/i.test(instr) ? 'rapido' : 'criativo', estilo: ((/ESTILO:\s*(\S+)/i.exec(instr) || [])[1] || '').toLowerCase(), efeitos: lerEfeitos((/EFEITOS:\s*(.*)/i.exec(instr) || [])[1] || ''), texto: (/TEXTO:\s*([\s\S]*)$/i.exec(instr) || [])[1] || '',
      escolhaMusica: ((/^M[ÚU]SICA:\s*(.*)$/im.exec(instr) || [])[1] || '').trim(), escolhaSons: ((/^SONS:\s*(.*)$/im.exec(instr) || [])[1] || '').trim(),
      escolhaCores: ((/^CORES:\s*(.*)$/im.exec(instr) || [])[1] || '').trim(),
      editavel: fs.existsSync(path.join(BASE, 'producao', projeto, campanha, nome, 'plano.json')),
      ultimaEdicao: lerTxt(path.join(BASE, 'producao', projeto, campanha, nome, 'edicoes', 'ultima-edicao.txt')),
      edicoes: ls(path.join(BASE, 'producao', projeto, campanha, nome, 'edicoes')).filter(f => /^plano-.*\.json$/.test(f)).length,
      objetivo: (/OBJETIVO:\s*(.*)/i.exec(instr) || [])[1] || '', cartoes: lerCartoes((/CART[ÕO]ES:\s*(.*)/i.exec(instr) || [])[1] || ''), extras: lerExtras(instr) };
  });
}
const escolha = (k, v) => { v = String(v || '').replace(/[\r\n]/g, ' ').trim().slice(0, 120); return v && !/^sortear$/i.test(v) ? `${k}: ${v}\n` : ''; };
const MUSICAS = path.join(BASE, 'MUSICAS');
const listarMusicas = () => ls(MUSICAS).filter(d => fs.statSync(path.join(MUSICAS, d)).isDirectory()).map(clima => ({ clima, faixas: ls(path.join(MUSICAS, clima)).filter(f => /\.(mp3|wav|ogg|m4a)$/i.test(f)) }));
// linhas da instrução que o painel não mostra (ex.: MÚSICA NA VOZ) voltam intactas ao salvar
const CHAVES_PAINEL = /^(TEMA|OBJETIVO|DURAÇÃO|DURACAO|CARTÕES|CARTOES|MODO|ESTILO|EFEITOS|MÚSICA|MUSICA|SONS|CORES)\s*:/i;
function lerExtras(instr) {
  const topo = String(instr || '').split(/^TEXTO:/im)[0];
  return topo.split(/\r?\n/).filter(l => l.trim() && /^[^\s:][^:]*:/.test(l) && !CHAVES_PAINEL.test(l.trim())).map(l => l.trim() + '\n').join('');
}
const lerCartoes = t => t.split('|').map(x => x.trim()).filter(Boolean).map(x => { const i = x.indexOf('='); return i < 0 ? { titulo: '', texto: x } : { titulo: x.slice(0, i).trim(), texto: x.slice(i + 1).trim() }; });
const campanhaInfo = (p, c) => { const W = pastaCamp(p, c); return { campanha: c, referencias: lerRefs(p, c), descricao: lerTxt(path.join(W, 'campanha.txt')), sugestoes: lerJson(path.join(W, 'sugestoes.json')), videos: videos(p, c) }; };

// ---------------------------------------------------------------- textos de contexto para o Claude
function contexto(projeto, campanha) {
  const cfg = lerCfg(projeto), a = lerAnalise(projeto);
  const desc = campanha ? lerTxt(path.join(pastaCamp(projeto, campanha), 'campanha.txt')) : '';
  return `Quem fala: ${cfg.nome || ''} — ${cfg.cargo || ''}. Projeto: ${projeto}.
Sobre o projeto/canal: ${lerTxt(path.join(BASE, projeto, 'perfil.txt')).slice(0, 1500) || 'sem descrição'}
${a ? `Análise do projeto — público: ${a.publico}; tom: ${a.tom}; pilares: ${(a.pilares || []).join(', ')}` : ''}
${campanha ? `Campanha: ${campanha}. ${desc ? 'Descrição da campanha: ' + desc.slice(0, 1500) : ''}` : ''}`;
}

// ---------------------------------------------------------------- roteiro pelo Claude
function roteiro({ projeto, campanha, tema, duracao, objetivo, obs, referencia }) {
  const ref = referencia && campanha ? lerRefs(projeto, campanha).find(r => r.url === referencia) : null;
  const d = durPrevista(duracao);
  const faixa = { 15: '26 a 30', 30: '58 a 64', 60: '120 a 130' }[d];
  const prompt = `Você escreve roteiros falados para vídeos verticais curtos (Reels/TikTok/Status), em português do Brasil.
${contexto(projeto, campanha)}
Tema: ${tema}
Objetivo do vídeo: ${objetivo}
Duração: ${d} segundos (já existe um encerramento visual de 3 s com o contato; NÃO leia telefone nem @ no texto).
Observações: ${obs || 'nenhuma'}
${ref ? `Vídeo de referência (analisado pelo Gemini) — use a ESTRUTURA e o estilo, nunca copie frases: gancho: ${ref.gancho}; estrutura: ${(ref.estrutura || []).join(' > ')}; ritmo: ${ref.ritmo}; chamada final: ${ref.chamada}; copiar: ${(ref.copiar || []).join('; ')}` : ''}

${instrSkills(skillsPara(projeto, objetivo))}

Regras:
- Exatamente ${faixa} palavras no texto falado (fala natural ~2,3 palavras/s).
- 1ª frase = gancho forte (pergunta ou fato surpreendente) que prende em 2 segundos.
- Frases curtas, linguagem simples, tom de conversa, sem emojis, sem hashtags.
- Termine com uma chamada curta para a ação ligada ao objetivo (ex.: "me chama que eu te explico").
- Leis, prazos, impostos e valores: só informação correta e atual no Brasil. Se algo depende do município ou pode ter mudado, diga "confira com um profissional" no texto e liste em "conferir".
- Profissões regulamentadas (corretor, médico, advogado, nutricionista…): nada de promessa de lucro, cura ou garantia; siga a ética da profissão. Se o perfil tiver uma informação obrigatória (CRECI, CRM, OAB…), ela já aparece no fim do vídeo.
Responda SOMENTE com JSON válido, sem texto fora dele:
{"nome":"nome curto do arquivo, 1 a 4 palavras, sem acentos","titulo":"título curto","texto":"o texto falado","cartoes":[{"titulo":"rótulo curto","texto":"destaque de até 4 palavras"}],"conferir":["pontos a conferir, se houver"]}
No máximo 3 cartões (números, prazos, passos-chave do texto).`;
  return claude(prompt, { skills: true, turnos: 5, prazo: 180000 }).then(j => {
    j.nome = nomeSeguro(j.nome || tema); j.palavras = (j.texto || '').split(/\s+/).filter(Boolean).length; j.duracao = d; return j;
  });
}
// ---------------------------------------------------------------- Gemini: assiste vídeos do YouTube (chave em app\gemini.txt, nunca vai para o navegador)
async function gemini(parts) {
  const chave = lerTxt(path.join(__dirname, 'gemini.txt')).trim();
  if (!chave) throw new Error('falta a chave do Gemini (app\\gemini.txt)');
  let ultimo;
  for (const modelo of ['gemini-3.5-flash', 'gemini-3.5-flash-lite']) {
    const r = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${modelo}:generateContent`, {
      method: 'POST', headers: { 'x-goog-api-key': chave, 'Content-Type': 'application/json' },
      body: JSON.stringify({ contents: [{ parts }], generationConfig: { responseMimeType: 'application/json' } }), signal: AbortSignal.timeout(240000) });
    const d = await r.json().catch(() => ({}));
    const txt = d?.candidates?.[0]?.content?.parts?.map(x => x.text || '').join('') || '';
    if (r.ok && txt) return JSON.parse(txt.slice(txt.indexOf('{'), txt.lastIndexOf('}') + 1));
    ultimo = d?.error?.message || 'sem resposta';
  }
  throw new Error('o Gemini não conseguiu: ' + ultimo);
}
const ehYoutube = u => /^https:\/\/(www\.|m\.)?(youtube\.com\/(watch\?|shorts\/|live\/)|youtu\.be\/)/.test(u || '');
const lerRefs = (p, c) => lerJson(path.join(pastaCamp(p, c), 'referencias.json')) || [];

const lerCorpo = async (req, lim) => JSON.parse((await corpo(req, lim)).toString('utf8'));
const campOk = (p, c) => projetoOk(p) && listarCampanhas(p).includes(c);

// ---------------------------------------------------------------- servidor
http.createServer(async (req, res) => {
  try {
    const url = new URL(req.url, 'http://localhost');
    const q = Object.fromEntries(url.searchParams);
    if (req.method === 'GET' && (url.pathname === '/' || url.pathname === '/index.html')) {
      res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store' }); return res.end(fs.readFileSync(path.join(__dirname, 'index.html')));
    }
    if (req.method === 'GET' && url.pathname === '/api/projetos')
      return json(res, 200, listarProjetos().map(p => ({ projeto: p, cfg: lerCfg(p), temLogo: fs.existsSync(path.join(BASE, p, 'MARCA', 'logo.png')), temFoto: fs.existsSync(path.join(BASE, p, 'MARCA', 'foto.jpg')), perfil: lerTxt(path.join(BASE, p, 'perfil.txt')), analise: lerAnalise(p), receita: lerJson(path.join(BASE, p, 'ultima-receita.json')), campanhas: listarCampanhas(p).map(c => campanhaInfo(p, c)) })));
    if (req.method === 'GET' && url.pathname === '/api/estimativa')
      return json(res, 200, { ...estimar(durPrevista(q.duracao), +q.fotos || 0, q.modo), fila: fila.length + (atual ? 1 : 0) });

    if (req.method === 'POST' && url.pathname === '/api/projeto') {
      const b = await lerCorpo(req, 1e5);
      const nome = nomeSeguro(b.projeto).toUpperCase();
      if (!nome) return json(res, 400, { erro: 'dê um nome ao projeto' });
      const P = path.join(BASE, nome);
      fs.mkdirSync(path.join(P, 'MARCA'), { recursive: true });
      const cfg = { nome: nome, cargo: '', selo: '', frase_final: 'Siga para mais conteúdos.', cta_rotulo: 'Fale comigo', cta_valor: '', cor_marca: '#0a6b7c', cor_escura: '#0e3038', cor_destaque: '#ffd34d', fundo_final: '#f4f7f6', ...lerCfg(nome), ...(b.cfg || {}) };
      fs.writeFileSync(path.join(P, 'config.json'), JSON.stringify(cfg, null, 2), 'utf8');
      if (typeof b.perfil === 'string') fs.writeFileSync(path.join(P, 'perfil.txt'), b.perfil, 'utf8');
      if (!listarCampanhas(nome).length) criarCampanha(nome, 'GERAL');
      return json(res, 200, { ok: true, projeto: nome });
    }
    if (req.method === 'POST' && url.pathname === '/api/marca') {   // logo (PNG) ou foto (JPG) do projeto
      if (!projetoOk(q.projeto) || !['logo', 'foto'].includes(q.tipo)) return json(res, 400, { erro: 'projeto ou tipo' });
      const dados = await corpo(req, 30e6), d = path.join(BASE, q.projeto, 'MARCA'); fs.mkdirSync(d, { recursive: true });
      const png = dados.slice(0, 4).toString('hex') === '89504e47', jpg = dados.slice(0, 2).toString('hex') === 'ffd8';
      if (q.tipo === 'logo' ? !png : !jpg) return json(res, 400, { erro: 'arquivo inválido' });
      fs.writeFileSync(path.join(d, q.tipo === 'logo' ? 'logo.png' : 'foto.jpg'), dados);
      return json(res, 200, { ok: true });
    }
    if (req.method === 'GET' && url.pathname === '/marca') {
      if (!projetoOk(q.projeto) || !['logo', 'foto'].includes(q.tipo)) return json(res, 400, { erro: 'projeto' });
      const f = path.join(BASE, q.projeto, 'MARCA', q.tipo === 'logo' ? 'logo.png' : 'foto.jpg');
      if (!fs.existsSync(f)) return json(res, 404, { erro: 'sem arquivo' });
      res.writeHead(200, { 'Content-Type': q.tipo === 'logo' ? 'image/png' : 'image/jpeg', 'Cache-Control': 'no-store' }); return res.end(fs.readFileSync(f));
    }
    if (req.method === 'POST' && url.pathname === '/api/campanha') {
      const b = await lerCorpo(req, 1e5);
      if (!projetoOk(b.projeto)) return json(res, 400, { erro: 'escolha o projeto primeiro' });
      if (!nomeSeguro(b.campanha)) return json(res, 400, { erro: 'dê um nome à campanha' });
      if (NAO_CAMPANHA.has(nomeCamp(b.campanha))) return json(res, 400, { erro: 'esse nome é reservado, escolha outro' });
      const c = criarCampanha(b.projeto, b.campanha);
      if (typeof b.descricao === 'string') fs.writeFileSync(path.join(pastaCamp(b.projeto, c), 'campanha.txt'), b.descricao, 'utf8');
      return json(res, 200, { ok: true, campanha: c });
    }
    if (req.method === 'POST' && url.pathname === '/api/analisar') {
      const b = await lerCorpo(req, 1e4);
      if (!projetoOk(b.projeto)) return json(res, 400, { erro: 'projeto' });
      const prompt = `Analise este projeto/canal para planejar vídeos verticais curtos (15, 30 e 60 s) em português do Brasil.
${contexto(b.projeto)}
A descrição pode conter links de site/canal ou caminhos de pastas no PC; se houver, leia-os com as ferramentas (só leitura).
Consulte com a ferramenta Skill: marketing:content-creation (só como referência, não crie arquivos).
Responda SOMENTE com JSON válido:
{"resumo":"2 frases sobre o projeto","publico":"quem assiste","tom":"tom de voz recomendado","pilares":["3 a 5 pilares de conteúdo"],"ideias":[${FORMATO_IDEIA}]}
Dê 12 ideias variadas, da mais forte para a menos forte (a 1ª é a que você gravaria hoje) (venda, autoridade, dúvidas frequentes, bastidores), práticas e específicas para esse público.`;
      const j = await claude(prompt, { ferramentas: true, skills: true, turnos: 14, prazo: 300000 });
      j.quando = new Date().toISOString();
      fs.writeFileSync(path.join(BASE, b.projeto, 'analise.json'), JSON.stringify(j, null, 1), 'utf8');
      return json(res, 200, j);
    }
    if (req.method === 'POST' && url.pathname === '/api/sugerir-campanha') {
      const b = await lerCorpo(req, 1e4);
      if (!campOk(b.projeto, b.campanha)) return json(res, 400, { erro: 'campanha' });
      const prompt = `Planeje uma SEQUÊNCIA de vídeos verticais curtos (15, 30 e 60 s), em português do Brasil, para esta campanha.
${contexto(b.projeto, b.campanha)}
Consulte com a ferramenta Skill: marketing:campaign-plan (só como referência, não crie arquivos).
Monte de 5 a 8 vídeos NA ORDEM de publicação, cada um com papel claro na campanha (ex.: apresentação, detalhes, dúvidas, prova/confiança, urgência, chamada final). Se a campanha for de um imóvel, use os dados da descrição; não invente números que não foram dados.
Responda SOMENTE com JSON válido:
{"estrategia":"2 frases sobre a lógica da sequência","ideias":[${FORMATO_IDEIA.replace('{"tema"', '{"etapa":"papel na campanha","tema"')}]}`;
      const j = await claude(prompt, { skills: true, turnos: 6, prazo: 240000 });
      j.quando = new Date().toISOString();
      fs.writeFileSync(path.join(pastaCamp(b.projeto, b.campanha), 'sugestoes.json'), JSON.stringify(j, null, 1), 'utf8');
      return json(res, 200, j);
    }
    if (req.method === 'POST' && url.pathname === '/api/referencia') {
      const b = await lerCorpo(req, 1e4);
      if (!campOk(b.projeto, b.campanha)) return json(res, 400, { erro: 'escolha o projeto e a campanha' });
      const link = String(b.url || '').trim();
      if (!ehYoutube(link)) return json(res, 400, { erro: 'cole um link do YouTube (vídeo público)' });
      const j = await gemini([{ file_data: { file_uri: link } }, { text: `Você é diretor de vídeos curtos verticais. Assista este vídeo (imagem e áudio) e analise o que o faz funcionar, para inspirar vídeos de: ${lerCfg(b.projeto).cargo || b.projeto}.
Responda em português do Brasil, SOMENTE JSON:
{"titulo":"do que trata, em até 8 palavras","resumo":"2 frases","gancho":"o que acontece/é dito nos 3 primeiros segundos e por que prende","estrutura":["partes do vídeo em ordem, curtas"],"ritmo":"cortes, duração das cenas, movimento","texto_na_tela":"como usa legendas e textos","chamada":"como termina / chamada para ação","copiar":["3 a 5 ideias para aproveitar nos nossos vídeos"],"duracao_s":numero}` }]);
      j.url = link; j.quando = new Date().toISOString();
      const refs = [j, ...lerRefs(b.projeto, b.campanha).filter(r => r.url !== link)].slice(0, 20);
      fs.writeFileSync(path.join(pastaCamp(b.projeto, b.campanha), 'referencias.json'), JSON.stringify(refs, null, 1), 'utf8');
      return json(res, 200, j);
    }
    if (req.method === 'POST' && url.pathname === '/api/roteiro') {
      const b = await lerCorpo(req, 1e5);
      if (!projetoOk(b.projeto) || !b.tema) return json(res, 400, { erro: 'escolha o projeto e escreva o tema' });
      return json(res, 200, await roteiro(b));
    }
    if (req.method === 'POST' && url.pathname === '/api/salvar') {
      const b = await lerCorpo(req, 1e5);
      const nome = nomeSeguro(b.nome);
      if (!campOk(b.projeto, b.campanha) || !nome) return json(res, 400, { erro: 'falta projeto, campanha ou nome' });
      const cart = (b.cartoes || []).filter(c => c && c.texto).map(c => `${(c.titulo || '').replace(/[|=]/g, ' ')}=${c.texto.replace(/[|=]/g, ' ')}`).join(' | ');
      const txt = `TEMA: ${b.tema || ''}\nOBJETIVO: ${b.objetivo || ''}\n${b.duracao === 'auto' ? '' : 'DURAÇÃO: ' + durPrevista(b.duracao) + '\n'}${cart ? 'CARTÕES: ' + cart + '\n' : ''}${b.modo === 'rapido' ? 'MODO: rapido\n' : 'MODO: criativo\n'}${ESTILOS.includes(b.estilo) ? 'ESTILO: ' + b.estilo + '\n' : ''}${efeitosTxt(b.efeitos)}${escolha('MÚSICA', b.musica)}${escolha('SONS', b.sons)}${escolha('CORES', b.cores)}${String(b.extras || '').split('\n').filter(l => l.trim()).map(l => l.replace(/[\r\n]+/g, ' ')).join('\n')}${b.extras ? '\n' : ''}\nTEXTO:\n${b.texto || ''}\n`;
      const d = path.join(pastaCamp(b.projeto, b.campanha), 'INSTRUÇÃO'); fs.mkdirSync(d, { recursive: true });
      fs.writeFileSync(path.join(d, nome + '.txt'), txt, 'utf8');
      return json(res, 200, { ok: true, nome });
    }
    if (req.method === 'POST' && url.pathname === '/api/video') {   // vídeo falando para a câmera: grava direto no disco (pode ser grande)
      const nome = nomeSeguro(q.nome);
      if (!campOk(q.projeto, q.campanha) || !nome) return json(res, 400, { erro: 'falta projeto, campanha ou nome' });
      const ext = ['.mp4', '.mov', '.webm', '.m4v'].includes('.' + (q.ext || '').toLowerCase()) ? '.' + q.ext.toLowerCase() : null;
      if (!ext) return json(res, 400, { erro: 'o vídeo deve ser MP4, MOV ou WEBM' });
      const W = pastaCamp(q.projeto, q.campanha), d = path.join(W, 'VIDEOS'); fs.mkdirSync(d, { recursive: true });
      const tmp = path.join(d, nome + '.enviando'), limite = 3e9; let n = 0;
      try {
        await new Promise((ok, erro) => {
          const out = fs.createWriteStream(tmp);
          req.on('data', c => { n += c.length; if (n > limite) { req.destroy(); out.destroy(); erro(new Error('vídeo grande demais (máx. 3 GB)')); } });
          req.on('error', erro); out.on('error', erro); out.on('finish', ok); req.pipe(out);
        });
      } catch (e) { try { fs.unlinkSync(tmp); } catch {} return json(res, 400, { erro: e.message }); }
      const agora = Date.now();   // versões anteriores com o mesmo nome viram "(antigo …)", nada é apagado
      ls(d).filter(f => semExt(f) === nome && f !== path.basename(tmp)).forEach(f => fs.renameSync(path.join(d, f), path.join(d, `${nome} (antigo ${agora})${path.extname(f)}`)));
      const dv = path.join(W, 'VOZES');   // uma voz com o mesmo nome teria prioridade e a imagem do vídeo seria ignorada
      ls(dv).filter(f => semExt(f) === nome).forEach(f => fs.renameSync(path.join(dv, f), path.join(dv, `${nome} (antigo ${agora})${path.extname(f)}`)));
      fs.renameSync(tmp, path.join(d, nome + ext));
      return json(res, 200, { ok: true, nome });
    }
    if (req.method === 'POST' && (url.pathname === '/api/voz' || url.pathname === '/api/foto')) {
      const nome = nomeSeguro(q.nome);
      if (!campOk(q.projeto, q.campanha) || !nome) return json(res, 400, { erro: 'falta projeto, campanha ou nome' });
      const W = pastaCamp(q.projeto, q.campanha);
      const extF = path.extname(q.arquivo || '').toLowerCase(), ehVideo = url.pathname === '/api/foto' && VIDEO_CENA.includes(extF);
      const dados = await corpo(req, ehVideo ? 600e6 : 200e6);
      if (url.pathname === '/api/voz') {
        const d = path.join(W, 'VOZES'); fs.mkdirSync(d, { recursive: true });
        ls(d).filter(f => semExt(f) === nome).forEach(f => fs.unlinkSync(path.join(d, f)));
        const ext = AUDIO.includes('.' + (q.ext || '').toLowerCase()) ? '.' + q.ext.toLowerCase() : '.webm';
        fs.writeFileSync(path.join(d, nome + ext), dados);
      } else {
        const ext = extF;
        if (!FOTO.includes(ext) && !ehVideo) return json(res, 400, { erro: 'envie foto (JPG, PNG, WEBP) ou vídeo (MP4, MOV, WEBM)' });
        const d = path.join(W, 'FOTOS', nome); fs.mkdirSync(d, { recursive: true });
        fs.writeFileSync(path.join(d, nomeSeguro(path.parse(q.arquivo).name) + ext), dados);
      }
      return json(res, 200, { ok: true });
    }
    if (req.method === 'POST' && url.pathname === '/api/produzir') {
      const b = await lerCorpo(req, 1e4);
      const nome = nomeSeguro(b.nome);
      if (!campOk(b.projeto, b.campanha) || !nome) return json(res, 400, { erro: 'falta projeto, campanha ou nome' });
      const item = { projeto: b.projeto, campanha: b.campanha, nome }, chave = chaveDe(item);
      if (atual && chaveDe(atual) === chave || fila.some(f => chaveDe(f) === chave)) return json(res, 200, { ok: true });
      const pronto = path.join(pastaCamp(b.projeto, b.campanha), 'PRONTOS', nome + '.mp4');
      if (fs.existsSync(pronto)) fs.renameSync(pronto, pronto.replace(/\.mp4$/, ` (antigo ${Date.now()}).mp4`));
      const v = videos(b.projeto, b.campanha).find(x => x.nome === nome) || {};
      fila.push({ ...item, fotos: v.fotos || 0, modo: v.modo });
      status[chave] = { estado: 'na fila', estimativa: v.estimativa };
      proximo();
      return json(res, 200, { ok: true });
    }
    if (req.method === 'POST' && url.pathname === '/api/editar') {   // ✏️ pedido de edição de um vídeo pronto (ou desfazer)
      const b = await lerCorpo(req, 2e4);
      const nome = nomeSeguro(b.nome), pedido = String(b.pedido || '').trim().slice(0, 2000);
      if (!campOk(b.projeto, b.campanha) || !nome) return json(res, 400, { erro: 'falta projeto, campanha ou nome' });
      if (!b.desfazer && pedido.length < 3) return json(res, 400, { erro: 'Escreva o que você quer mudar no vídeo.' });
      const item = { projeto: b.projeto, campanha: b.campanha, nome }, chave = chaveDe(item);
      if (atual && chaveDe(atual) === chave || fila.some(f => chaveDe(f) === chave)) return json(res, 400, { erro: 'Este vídeo já está em produção. Espere terminar.' });
      const dir = path.join(BASE, 'producao', b.projeto, nomeCamp(b.campanha), nome);
      if (!fs.existsSync(path.join(dir, 'plano.json'))) return json(res, 400, { erro: 'Este vídeo foi feito no modo Rápido: a edição por pedido só funciona no modo Criativo. Use ✎ Abrir para editar.' });
      let editar = 'desfazer';
      if (!b.desfazer) { fs.mkdirSync(path.join(dir, 'edicoes'), { recursive: true }); editar = path.join(dir, 'edicoes', 'pedido.txt'); fs.writeFileSync(editar, pedido, 'utf8'); }
      const v = videos(b.projeto, b.campanha).find(x => x.nome === nome) || {};
      fila.push({ ...item, fotos: v.fotos || 0, modo: v.modo, editar });
      status[chave] = { estado: 'na fila', estimativa: v.estimativa };
      proximo();
      return json(res, 200, { ok: true });
    }
    if (req.method === 'GET' && url.pathname === '/api/musicas') return json(res, 200, listarMusicas());
    if (req.method === 'GET' && url.pathname === '/musica') {   // ▶ ouvir uma música da biblioteca
      const [clima, f] = String(q.f || '').split('/');
      const ok = listarMusicas().some(m => m.clima === clima && m.faixas.includes(f));
      if (!ok) return json(res, 404, { erro: 'não encontrada' });
      const arq = path.join(MUSICAS, clima, f);
      res.writeHead(200, { 'Content-Type': 'audio/mpeg', 'Content-Length': fs.statSync(arq).size });
      return fs.createReadStream(arq).pipe(res);
    }
    if (req.method === 'POST' && url.pathname === '/api/abrir-pasta') {   // 📂 abre a pasta PRONTOS com o vídeo selecionado
      const b = await lerCorpo(req, 1e4);
      if (!campOk(b.projeto, b.campanha)) return json(res, 400, { erro: 'campanha' });
      const dir = path.join(pastaCamp(b.projeto, b.campanha), 'PRONTOS'), arq = path.join(dir, nomeSeguro(b.nome) + '.mp4');
      const [cmd, args] = WIN ? ['explorer.exe', fs.existsSync(arq) ? ['/select,', arq] : [dir]] : process.platform === 'darwin' ? ['open', fs.existsSync(arq) ? ['-R', arq] : [dir]] : ['xdg-open', [dir]];
      spawn(cmd, args, { detached: true, stdio: 'ignore' }).unref();
      return json(res, 200, { ok: true });
    }
    if (req.method === 'POST' && url.pathname === '/api/acordar') return json(res, 200, { ok: true, msg: acordar('botão') });
    if (req.method === 'GET' && url.pathname === '/api/efeitos') return json(res, 200, EFEITOS);
    if (req.method === 'GET' && /^\/galeria\/[a-z0-9-]+\.(mp4|jpg)$/.test(url.pathname)) {
      const f = path.join(__dirname, 'galeria', path.basename(url.pathname));
      if (!fs.existsSync(f)) { res.writeHead(404); return res.end(); }
      res.writeHead(200, {'Content-Type': f.endsWith('.jpg') ? 'image/jpeg' : 'video/mp4', 'Cache-Control': 'max-age=3600', 'Content-Length': fs.statSync(f).size});
      return fs.createReadStream(f).pipe(res);
    }
    if (req.method === 'GET' && url.pathname === '/api/legenda') {
      if (!campOk(q.projeto, q.campanha)) return json(res, 400, { erro: 'campanha' });
      const nome = nomeSeguro(q.nome), W = pastaCamp(q.projeto, q.campanha);
      const f = path.join(W, 'PRONTOS', nome + ' - descrição.txt'), chave = W + '|' + nome;
      if (fs.existsSync(f) && !q.refazer) return json(res, 200, { texto: fs.readFileSync(f, 'utf8') });
      if (!gerandoLegenda.has(chave)) {
        if (q.refazer && fs.existsSync(f)) fs.renameSync(f, f.replace(/\.txt$/, ` (antiga ${Date.now()}).txt`));
        gerandoLegenda.add(chave);
        const p = py([path.join(__dirname, 'legenda.py'), path.join(BASE, q.projeto), W, nome], { cwd: __dirname });
        p.on('close', () => gerandoLegenda.delete(chave)); p.on('error', () => gerandoLegenda.delete(chave));
      }
      return json(res, 200, { gerando: true });
    }
    if (req.method === 'GET' && url.pathname === '/video') {
      if (!campOk(q.projeto, q.campanha)) return json(res, 400, { erro: 'campanha' });
      const f = path.join(pastaCamp(q.projeto, q.campanha), 'PRONTOS', nomeSeguro(q.nome) + '.mp4');
      if (!fs.existsSync(f)) return json(res, 404, { erro: 'não encontrado' });
      const tam = fs.statSync(f).size; const r = /bytes=(\d+)-(\d*)/.exec(req.headers.range || '');
      if (r) {
        const ini = +r[1], fim = r[2] ? +r[2] : tam - 1;
        res.writeHead(206, { 'Content-Type': 'video/mp4', 'Content-Range': `bytes ${ini}-${fim}/${tam}`, 'Accept-Ranges': 'bytes', 'Content-Length': fim - ini + 1 });
        return fs.createReadStream(f, { start: ini, end: fim }).pipe(res);
      }
      res.writeHead(200, { 'Content-Type': 'video/mp4', 'Content-Length': tam, 'Accept-Ranges': 'bytes' });
      return fs.createReadStream(f).pipe(res);
    }
    json(res, 404, { erro: 'não encontrado' });
  } catch (e) { json(res, 500, { erro: e.message }); }
}).listen(PORT, '127.0.0.1', () => console.log(`Estúdio no ar: http://localhost:${PORT}  (feche esta janela para desligar)`));
