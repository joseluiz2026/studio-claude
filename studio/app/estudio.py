"""Estúdio de Vídeos Explicativos — monta vídeos verticais (15 s ou 30 s) sozinho.

Uso:  py -3 estudio.py CORRETOR            (faz todos os vídeos novos do projeto)
      py -3 estudio.py CORRETOR ITBI       (só o vídeo "ITBI")
      py -3 estudio.py CORRETOR ITBI --so-preparar   (prepara sem renderizar)

Para cada NOME em <PROJETO>/VOZES (ou VIDEOS) que ainda não tem <PROJETO>/PRONTOS/NOME.mp4:
  voz tratada + legenda palavra por palavra + fotos com movimento (FOTOS/NOME/) ou fundo animado
  + cartões (cartoes.json feito pelo Claude, ou campos da INSTRUÇÃO) + assinatura + trilha/efeitos
  + encerramento com contato (config.json do projeto).
"""
import json, math, os, re, shutil, subprocess, sys, time

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = os.path.join(BASE, "app")
PROD = os.path.join(BASE, "producao")
MOTOR = os.path.join(BASE, "motor")   # motor Remotion (render) + whisper local (transcrição)
MOTION = APP   # motor de efeitos sonoros (sfx, MIT) vem junto, em app/sfx
AUDIO_EXT = (".mp3", ".wav", ".m4a", ".ogg", ".opus", ".aac", ".mp4", ".mov", ".webm")
FOTO_EXT = (".jpg", ".jpeg", ".png", ".webp")
FINAL = 3.0          # segundos do encerramento
FORMATOS = (15, 30, 60)
W, H = 1080, 1920


def run(cmd, cwd=None, check=True):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if check and r.returncode:
        raise RuntimeError(f"falhou: {' '.join(map(str, cmd))[:200]}\n{(r.stderr or r.stdout)[-1500:]}")
    return r


def ff(*a):
    run(["ffmpeg", "-v", "error", "-y", *a])


def duracao(path):
    return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]).stdout.strip())


def dims(path):
    w, h = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", path]).stdout.strip().split(",")[:2]
    return int(w), int(h)


def esc(s):
    return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def ler_instrucao(path):
    campos, livre = {}, []
    if not os.path.exists(path):
        return campos, ""
    texto = False
    for linha in open(path, encoding="utf-8", errors="replace"):
        if re.match(r"\s*TEXTO\s*:", linha):
            texto = True
            continue
        if texto:
            livre.append(linha.strip())
            continue
        m = re.match(r"\s*([A-ZÀ-Ý ]{3,20})\s*:\s*(.+)", linha)
        if m and m.group(2).strip() and "..." not in m.group(2):
            campos[m.group(1).strip().upper()] = m.group(2).strip()
        elif linha.strip():
            livre.append(linha.strip())
    return campos, "\n".join(livre)


# ---------------------------------------------------------------- áudio
def tem_musica(origem, ini=0.0, dur=None):
    """Gravação com música de fundo quase não tem silêncio: as pausas entre as frases continuam com som."""
    corte = ["-ss", f"{ini:.2f}"] + (["-t", f"{dur:.2f}"] if dur else [])
    r = run(["ffmpeg", "-hide_banner"] + corte + ["-i", origem, "-vn", "-af", "silencedetect=noise=-42dB:d=0.3", "-f", "null", "-"], check=False)
    total = dur
    if not total:
        d = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
        total = int(d.group(1)) * 3600 + int(d.group(2)) * 60 + float(d.group(3)) - ini if d else 0
    mudo = sum(float(x) for x in re.findall(r"silence_duration: ([\d.]+)", r.stderr))
    return total > 8 and mudo / total < 0.04


def escolher_tomada(origem, pasta):
    """Se o arquivo tem a fala gravada mais de uma vez (separadas por um silêncio longo), fica com uma só:
    a que tem música de fundo, ou a última. Devolve (arquivo, tem_musica, aviso)."""
    r = run(["ffmpeg", "-hide_banner", "-i", origem, "-vn", "-af", "silencedetect=noise=-50dB:d=4", "-f", "null", "-"], check=False)
    d = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
    total = int(d.group(1)) * 3600 + int(d.group(2)) * 60 + float(d.group(3)) if d else 0
    ini = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", r.stderr)]
    fim = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    trechos, a = [], 0.0
    for s0, s1 in zip(ini, fim + [total] * (len(ini) - len(fim))):
        if s0 - a > 3: trechos.append((a, s0))
        a = s1
    if total - a > 3: trechos.append((a, total))
    if len(trechos) <= 1:
        return origem, tem_musica(origem), ""
    com = [t for t in trechos if tem_musica(origem, t[0], t[1] - t[0])]
    t = com[0] if len(com) == 1 else trechos[-1]
    saida = os.path.join(pasta, "assets", "voz-tomada.wav")
    ff("-ss", f"{max(0, t[0] - 0.2):.2f}", "-t", f"{t[1] - t[0] + 0.5:.2f}", "-i", origem, "-vn", "-ac", "2", "-ar", "48000", saida)
    aviso = f"A gravação tinha a fala {len(trechos)} vezes; usei a {'que tem música' if len(com) == 1 else 'última'} ({t[0]:.0f}s a {t[1]:.0f}s)."
    return saida, len(com) == 1 or tem_musica(saida), aviso


def preparar_voz(origem, pasta, limite, musica=False):
    if musica:   # narração + música juntas: não limpa ruído (estragaria a música), só nivela o volume
        final = os.path.join(pasta, "assets", "voz.wav")
        ff("-i", origem, "-vn", "-af", "silenceremove=start_periods=1:start_threshold=-55dB:start_silence=0.1,"
           "loudnorm=I=-15:TP=-1.5:LRA=9,aresample=48000", "-ac", "2", final)
        return duracao(final), 1.0
    bruto = os.path.join(pasta, "assets", "voz-bruta.wav")
    ff("-i", origem, "-vn", "-ac", "1", "-ar", "48000", bruto)
    # corta silêncio do começo e do fim
    cadeia = ("silenceremove=start_periods=1:start_threshold=-40dB:start_silence=0.15,"
              "areverse,silenceremove=start_periods=1:start_threshold=-40dB:start_silence=0.25,areverse,"
              "highpass=f=80,afftdn=nr=10:nf=-45,equalizer=f=250:t=q:w=1.2:g=-2.5,equalizer=f=3200:t=q:w=1.0:g=2,"
              "highshelf=f=9000:g=2,deesser=i=0.4,acompressor=threshold=0.1:ratio=3:attack=8:release=120:makeup=1.5")
    limpa = os.path.join(pasta, "assets", "voz-limpa.wav")
    ff("-i", bruto, "-af", cadeia, limpa)
    d = duracao(limpa)
    tempo = 1.0
    if d > limite:
        tempo = min(1.10, d / limite)
    final = os.path.join(pasta, "assets", "voz.wav")
    ff("-i", limpa, "-af", f"atempo={tempo:.4f},loudnorm=I=-16:TP=-1.5:LRA=7,aresample=48000", "-ac", "2", final)
    return duracao(final), tempo


def transcrever(pasta, musica=False):
    """Palavra por palavra com tempo, pelo whisper local (grátis). Guarda em cache pela impressão digital da voz.
    Com música de fundo, a legenda é tirada de uma cópia com a faixa da voz realçada."""
    import hashlib
    voz = os.path.join(pasta, "assets", "voz.wav")
    marca = hashlib.md5(open(voz, "rb").read()).hexdigest()[:12]
    p = os.path.join(pasta, "assets", f"transcript-{marca}.json")
    if musica and not os.path.exists(p):
        so_voz = os.path.join(pasta, "assets", "voz-sem-musica.wav")
        # realça só a faixa da voz (testado: melhor que o filtro RNNoise, que apagava sílabas junto com a música)
        ff("-i", voz, "-af", "highpass=f=150,lowpass=f=5000,loudnorm=I=-16", "-ac", "1", "-ar", "16000", so_voz)
        voz = so_voz
    if not os.path.exists(p):
        r = run([sys.executable, os.path.join(MOTOR, "transcrever.py"), voz, p], check=False)
        if not os.path.exists(p):
            raise RuntimeError("não consegui transcrever a voz:\n" + (r.stdout + r.stderr)[-800:])
    palavras = json.load(open(p, encoding="utf-8"))
    return [{"text": w["text"].strip(), "start": float(w["start"]), "end": float(w["end"])}
            for w in palavras if w.get("text", "").strip()]


def alinhar_texto(palavras, texto):
    """Legenda com as palavras CERTAS do texto colado pelo autor e os tempos da transcrição.
    As palavras que batem servem de âncora; as do meio recebem o tempo repartido. Devolve None se o texto não bate com a fala."""
    import difflib, unicodedata
    norm = lambda w: re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFD", w.lower()).encode("ascii", "ignore").decode())
    alvo = [w for w in re.split(r"\s+", texto.strip()) if norm(w)]
    if len(alvo) < 5 or not palavras:
        return None
    a, b = [norm(w["text"]) for w in palavras], [norm(w) for w in alvo]
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    blocos = [m for m in sm.get_matching_blocks() if m.size]
    if sum(m.size for m in blocos) < 0.4 * len(b):
        return None
    tempo = [None] * len(b)
    for m in blocos:
        for k in range(m.size):
            w = palavras[m.a + k]; tempo[m.b + k] = (w["start"], w["end"])
    # o texto pode ter um pedaço que a fala não tem (ou vice-versa): fica só o trecho que foi falado
    pri = next(i for i, x in enumerate(tempo) if x); ult = max(i for i, x in enumerate(tempo) if x)
    # pontas que a transcrição não reconheceu (música por cima): repartem o tempo de fala que sobrou antes/depois
    ini_fala, fim_fala = palavras[0]["start"], palavras[-1]["end"]
    if pri > 0 and tempo[pri][0] - ini_fala > 0.12 * pri:
        n = pri; t0, t1 = ini_fala, tempo[pri][0]
        for k in range(n): tempo[k] = (t0 + (t1 - t0) * k / n, t0 + (t1 - t0) * (k + 1) / n)
        pri = 0
    if ult < len(b) - 1 and fim_fala - tempo[ult][1] > 0.12 * (len(b) - 1 - ult):
        n = len(b) - 1 - ult; t0, t1 = tempo[ult][1], fim_fala
        for k in range(n): tempo[ult + 1 + k] = (t0 + (t1 - t0) * k / n, t0 + (t1 - t0) * (k + 1) / n)
        ult = len(b) - 1
    i = pri
    while i <= ult:
        if tempo[i]:
            i += 1; continue
        j = i
        while not tempo[j]: j += 1
        t0, t1 = tempo[i - 1][1], tempo[j][0]
        n = j - i
        for k in range(n):
            tempo[i + k] = (t0 + (t1 - t0) * k / n, t0 + (t1 - t0) * (k + 1) / n)
        i = j
    return [{"text": alvo[k], "start": round(tempo[k][0], 3), "end": round(max(tempo[k][1], tempo[k][0] + 0.05), 3)} for k in range(pri, ult + 1)]


def grupos_legenda(palavras, max_pal=4):
    grupos, atual = [], []
    for i, w in enumerate(palavras):
        if atual:
            gap = w["start"] - atual[-1]["end"]
            fim_frase = atual[-1]["text"][-1:] in ".?!…"
            virgula = atual[-1]["text"][-1:] in ",;:" and len(atual) >= 2
            if gap > 0.25 or fim_frase or virgula or len(atual) >= max_pal:
                grupos.append(atual); atual = []
        atual.append(w)
    if atual:
        grupos.append(atual)
    return grupos


def efeitos_da_instrucao(campos):
    """EFEITOS: transicao=luz; camera=pan; texto=flip3d; destaque=risco; fundo=cinema+grao"""
    e = {}
    for parte in (campos.get("EFEITOS") or "").split(";"):
        c, _, v = parte.partition("=")
        c, v = c.strip().lower(), v.strip().lower()
        if c in ("transicao", "camera", "texto", "destaque") and v:
            e[c] = v
        elif c == "fundo" and v:
            e[c] = [x.strip() for x in v.split("+") if x.strip()]
    return e


def grupos_tempo(grupos, fim):
    saida = []
    for g, ws in enumerate(grupos):
        st = max(0.1, ws[0]["start"] - 0.08)
        en = ws[-1]["end"] + 0.12
        nxt = grupos[g + 1][0]["start"] - 0.08 if g + 1 < len(grupos) else fim
        if nxt - en < 0.5:
            en = nxt
        saida.append({"st": round(st, 3), "en": round(min(en, fim), 3), "words": ws})
    return saida


# ---------------------------------------------------------------- imagens
def preparar_fotos(fotos, pasta):
    saida = []
    img = os.path.join(pasta, "assets", "img")
    os.makedirs(img, exist_ok=True)
    for i, f in enumerate(fotos):
        w, h = dims(f)
        nome = f"f{i}"
        if h / w >= 1.3 and h >= 1300:  # vertical boa: tela cheia
            ff("-i", f, "-vf", "scale=1242:2208:force_original_aspect_ratio=increase,crop=1242:2208", "-q:v", "3", os.path.join(img, nome + ".jpg"))
            saida.append({"modo": "cheia", "src": f"assets/img/{nome}.jpg"})
        elif w / h >= 1.2 and h >= 1300:  # horizontal grande: recorte vertical central
            ff("-i", f, "-vf", "crop=ih*9/16:ih,scale=1242:2208", "-q:v", "3", os.path.join(img, nome + ".jpg"))
            saida.append({"modo": "cheia", "src": f"assets/img/{nome}.jpg"})
        else:  # pequena ou quadrada: cartão sobre fundo desfocado
            ff("-i", f, "-vf", "scale=1242:2208:force_original_aspect_ratio=increase,crop=1242:2208,gblur=sigma=40,eq=brightness=-0.08", "-q:v", "4", os.path.join(img, nome + "-fundo.jpg"))
            ff("-i", f, "-vf", "scale='min(1200,iw)':-2", "-q:v", "3", os.path.join(img, nome + ".jpg"))
            cw, ch = dims(os.path.join(img, nome + ".jpg"))
            alt = min(int(940 * ch / cw), 760)
            saida.append({"modo": "cartao", "src": f"assets/img/{nome}.jpg", "fundo": f"assets/img/{nome}-fundo.jpg", "alt": alt})
    return saida


def cortes(grupos, dur, n_fotos):
    alvo = min(3.5, max(2.2, dur / max(1, n_fotos))) if n_fotos else 2.6
    inicios = [g[0]["start"] for g in grupos]
    t, lista = 0.0, [0.0]
    for s in inicios:
        if s - t >= alvo and dur - s >= 1.2:
            lista.append(s - 0.1); t = s
    return lista


# ---------------------------------------------------------------- HTML
HEAD = '<!doctype html>\n<html lang="pt-BR">\n<head><meta charset="UTF-8" /><meta name="viewport" content="width=1080, height=1920" />\n<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>\n<style>*{margin:0;padding:0;box-sizing:border-box}html,body{width:1080px;height:1920px;overflow:hidden;background:%ESCURA%}#root{width:100%;height:100%;font-family:"Montserrat",sans-serif}</style></head>\n'


def scene(cid, css, corpo, js):
    return (f'<template>\n<style>\n#root{{position:absolute;inset:0;overflow:hidden}}\n{css}\n</style>\n'
            f'<div id="root" data-composition-id="{cid}" data-width="1080" data-height="1920">\n{corpo}\n</div>\n'
            f'<script>\nconst tl = gsap.timeline({{ paused: true }});\n{js}\nwindow.__timelines["{cid}"] = tl;\n</script>\n</template>\n')


def html_fundo(fotos, video, cuts, dur, cfg):
    css = (f"#root{{background:radial-gradient(120% 80% at 50% 30%, {cfg['cor_marca']} 0%, {cfg['cor_escura']} 65%)}}"
           ".tom{position:absolute;inset:0;overflow:hidden}"
           ".tom img.cheia{position:absolute;left:-81px;top:-144px;width:1242px;height:2208px;object-fit:cover}"
           ".tom .sombra{position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,.25) 0%,rgba(0,0,0,0) 28%,rgba(0,0,0,0) 45%,rgba(0,0,0,.55) 75%,rgba(0,0,0,.3) 100%)}"
           ".cartao{position:absolute;left:70px;width:940px;border-radius:28px;overflow:hidden;box-shadow:0 30px 80px rgba(0,0,0,.45);border:6px solid rgba(255,255,255,.92)}"
           ".cartao img{display:block;width:100%;height:100%;object-fit:cover}"
           ".bola{position:absolute;border-radius:50%;opacity:.35}"
           "#vid{position:absolute;left:0;top:0;width:1080px;height:1920px;object-fit:cover}")
    corpo, js = [], []
    if video:
        corpo.append(f'<video id="vid" class="clip" src="{video}" muted playsinline data-start="0" data-duration="{dur:.2f}" style="z-index:1"></video>')
        corpo.append('<div id="vsombra" class="clip tom" data-start="0" data-duration="%.2f" style="z-index:2"><div class="sombra"></div></div>' % dur)
    elif fotos:
        for i, t in enumerate(cuts):
            fim = cuts[i + 1] + 0.2 if i + 1 < len(cuts) else dur
            d = fim - t
            f = fotos[i % len(fotos)]
            if f["modo"] == "cheia":
                corpo.append(f'<div id="t{i}" class="clip tom" data-start="{t:.2f}" data-duration="{d:.2f}" style="z-index:{i+1}"><img id="t{i}-i" class="cheia" src="{f["src"]}" alt="" /><div class="sombra"></div></div>')
                js.append(f'tl.fromTo("#t{i}-i",{{scale:1,xPercent:{-1.5 if i%2 else 1.5}}},{{scale:1.09,xPercent:0,duration:{d:.2f},ease:"none"}},{t:.2f});')
            else:
                top = 300 + max(0, (640 - f["alt"]) // 2)
                corpo.append(f'<div id="t{i}" class="clip tom" data-start="{t:.2f}" data-duration="{d:.2f}" style="z-index:{i+1}"><img id="t{i}-f" class="cheia" src="{f["fundo"]}" alt="" /><div id="t{i}-c" class="cartao" style="top:{top}px;height:{f["alt"]}px"><img src="{f["src"]}" alt="" /></div></div>')
                js.append(f'tl.fromTo("#t{i}-c",{{y:70,scale:.94}},{{y:0,scale:1,duration:.55,ease:"power3.out"}},{t+0.05:.2f});')
                js.append(f'tl.fromTo("#t{i}-f",{{scale:1.05}},{{scale:1.12,duration:{d:.2f},ease:"none"}},{t:.2f});')
            if i:
                js.append(f'tl.fromTo("#t{i}",{{opacity:0}},{{opacity:1,duration:.2,ease:"power1.out"}},{t:.2f});')
    else:  # fundo animado com a cor da marca
        for i, (x, y, s, c) in enumerate([(-200, 200, 700, cfg["cor_marca"]), (600, 900, 800, cfg["cor_destaque"]), (100, 1400, 600, "#ffffff")]):
            corpo.append(f'<div id="b{i}" class="clip bola" data-start="0" data-duration="{dur:.2f}" style="left:{x}px;top:{y}px;width:{s}px;height:{s}px;z-index:1"><div id="b{i}-i" style="width:100%;height:100%;border-radius:50%;background:radial-gradient(circle,{c} 0%,transparent 70%)"></div></div>')
            js.append(f'tl.fromTo("#b{i}-i",{{x:0,y:0,scale:1}},{{x:{[120,-140,90][i]},y:{[160,-120,-180][i]},scale:{[1.2,0.9,1.15][i]},duration:{dur:.2f},ease:"sine.inOut"}},0);')
    return scene("fundo", css, "\n".join(corpo), "\n".join(js))


def html_legendas(grupos, cfg, fim):
    css = ('.grupo{position:absolute;left:0;width:1080px;top:1010px;height:230px;display:flex;align-items:flex-end;justify-content:center;overflow:visible}'
           '.linha{max-width:860px;text-align:center;font-family:"Montserrat",sans-serif;font-weight:800;font-size:66px;line-height:1.12;color:#fff;'
           'text-shadow:0 4px 18px rgba(0,0,0,.75),0 2px 4px rgba(0,0,0,.6)}')
    corpo, js = [], []
    for g, ws in enumerate(grupos):
        st = max(0.1, ws[0]["start"] - 0.08)
        en = ws[-1]["end"] + 0.12
        nxt = grupos[g + 1][0]["start"] - 0.08 if g + 1 < len(grupos) else fim
        if nxt - en < 0.5:
            en = nxt
        en = min(en, fim)
        spans = " ".join(f'<span id="p{g}-{k}">{esc(w["text"])}</span>' for k, w in enumerate(ws))
        corpo.append(f'<div id="g{g}" class="clip grupo" data-start="{st:.2f}" data-duration="{en-st:.2f}"><div class="linha">{spans}</div></div>')
        js.append(f'tl.fromTo("#g{g} .linha",{{opacity:0,y:18}},{{opacity:1,y:0,duration:.18,ease:"power2.out"}},{st:.2f});')
        for k, w in enumerate(ws):
            js.append(f'tl.fromTo("#p{g}-{k}",{{color:"#ffffff"}},{{color:"{cfg["cor_destaque"]}",duration:.08}},{w["start"]:.2f});')
        js.append(f'tl.to("#g{g} .linha",{{opacity:0,duration:.12,ease:"power2.in"}},{en-0.12:.2f});')
        js.append(f'tl.set("#g{g} .linha",{{opacity:0}},{en:.2f});')
    return scene("legendas", css, "\n".join(corpo), "\n".join(js))


def html_cartoes(cartoes, cfg):
    css = (f'.cartao-t{{position:absolute;left:0;width:1080px;top:330px;display:flex;justify-content:center}}'
           f'.caixa{{max-width:900px;padding:26px 44px 30px;border-radius:30px;background:#fff;box-shadow:0 24px 60px rgba(0,0,0,.35);text-align:center;font-family:"Montserrat",sans-serif}}'
           f'.caixa .tit{{font-size:40px;font-weight:700;color:{cfg["cor_marca"]};text-transform:uppercase;letter-spacing:.04em}}'
           f'.caixa .txt{{font-size:72px;font-weight:800;color:{cfg["cor_escura"]};line-height:1.08}}')
    corpo, js = [], []
    for i, c in enumerate(cartoes):
        t, d = float(c["t"]), float(c.get("d", 2.4))
        tit = f'<div class="tit">{esc(c.get("titulo",""))}</div>' if c.get("titulo") else ""
        corpo.append(f'<div id="c{i}" class="clip cartao-t" data-start="{t:.2f}" data-duration="{d:.2f}"><div id="c{i}-x" class="caixa">{tit}<div class="txt">{esc(c["texto"])}</div></div></div>')
        js.append(f'tl.fromTo("#c{i}-x",{{opacity:0,scale:.7,y:-20}},{{opacity:1,scale:1,y:0,duration:.35,ease:"back.out(1.8)"}},{t:.2f});')
        js.append(f'tl.to("#c{i}-x",{{opacity:0,y:-20,duration:.15,ease:"power2.in"}},{t+d-0.15:.2f});')
    return scene("cartoes", css, "\n".join(corpo), "\n".join(js))


def html_assinatura(cfg):
    selo = f' · {esc(cfg["selo"])}' if cfg.get("selo") else ""
    css = (f'#ass{{position:absolute;left:0;width:1080px;top:1268px;display:flex;justify-content:center}}'
           f'#ass-x{{padding:10px 28px 12px;border-radius:999px;background:{cfg["cor_escura"]}cc;color:#fff;font-family:"Montserrat",sans-serif;font-weight:700;font-size:30px}}')
    corpo = f'<div id="ass" class="clip" data-start="0.3" data-duration="3.4"><div id="ass-x">{esc(cfg["nome"])}{selo}</div></div>'
    js = ('tl.fromTo("#ass-x",{opacity:0,y:20},{opacity:1,y:0,duration:.3,ease:"power2.out"},0.3);'
          'tl.to("#ass-x",{opacity:0,duration:.2},3.5);')
    return scene("assinatura", css, corpo, js)


def _lum(rgb):
    c = [v / 255 for v in rgb]
    c = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def _hex(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def fundo_da_logo(cfg, logo):
    """Decide sozinho: logo direto no fundo do encerramento, ou num cartão da cor que dá mais contraste."""
    from PIL import Image
    im = Image.open(logo).convert("RGBA")
    im.thumbnail((300, 300))
    px = [p for p in im.getdata() if p[3] > 128]
    if not px:
        return None
    cor = tuple(sum(p[i] for p in px) / len(px) for i in range(3))
    contraste = lambda a, b: (max(_lum(a), _lum(b)) + 0.05) / (min(_lum(a), _lum(b)) + 0.05)
    if contraste(cor, _hex(cfg["fundo_final"])) >= 2.5:
        return None                                   # aparece bem: fica sem fundo
    opcoes = ["#ffffff", cfg["cor_escura"], cfg["cor_marca"], "#111111"]
    return max(opcoes, key=lambda h: contraste(cor, _hex(h)))


def html_final(cfg, tem_logo, frase, cartao_logo=None):
    claro = cfg["fundo_final"].lower() in ("#f4f7f6", "#ffffff", "#fff", "#f4f6fb")
    cor_txt = cfg["cor_escura"] if claro else "#ffffff"
    topo = ('<div id="e-logo" class="clip" data-start="0" data-duration="%.2f"><img id="e-logo-i" src="assets/logo.png" alt="" /></div>' % FINAL
            if tem_logo else '<div id="e-logo" class="clip" data-start="0" data-duration="%.2f"><div id="e-logo-i" class="nome">%s</div></div>' % (FINAL, esc(cfg["nome"])))
    css = (f'#root{{background:{cfg["fundo_final"]}}}'
           f'#e-logo{{position:absolute;left:240px;top:320px;width:600px;height:470px;display:flex;align-items:center;justify-content:center}}'
           f'#e-logo img{{max-width:600px;max-height:470px;object-fit:contain}}'
           + ('#e-logo-i{background:%s;border-radius:40px;padding:44px 52px;box-shadow:0 18px 50px rgba(0,0,0,.28);box-sizing:border-box;max-width:600px;max-height:470px}'
              % cartao_logo if tem_logo and cartao_logo else '')
           +
           f'#e-logo .nome{{font-family:"Montserrat",sans-serif;font-weight:800;font-size:64px;text-align:center;color:{cor_txt}}}'
           f'#e-frase{{position:absolute;left:90px;width:900px;top:840px;text-align:center;font-family:"Montserrat",sans-serif;font-weight:800;font-size:58px;line-height:1.12;color:{cor_txt}}}'
           f'#e-bot{{position:absolute;left:0;width:1080px;top:1070px;display:flex;justify-content:center}}'
           f'#e-bot-i{{display:flex;flex-direction:column;align-items:center;padding:16px 64px 20px;border-radius:999px;background:#1fae54;color:#fff;font-family:"Montserrat",sans-serif;box-shadow:0 18px 40px rgba(0,0,0,.25)}}'
           f'#e-bot-i small{{font-size:34px;font-weight:600}}#e-bot-i b{{font-size:56px;font-weight:800}}')
    corpo = (topo + f'\n<div id="e-frase" class="clip" data-start="0.2" data-duration="{FINAL-0.2:.2f}"><div id="e-frase-i">{esc(frase)}</div></div>'
             f'\n<div id="e-bot" class="clip" data-start="0.6" data-duration="{FINAL-0.6:.2f}"><div id="e-bot-i"><small>{esc(cfg["cta_rotulo"])}</small><b>{esc(cfg["cta_valor"])}</b></div></div>')
    js = ('tl.fromTo("#e-logo-i",{opacity:0,scale:.85},{opacity:1,scale:1,duration:.4,ease:"back.out(1.6)"},0);'
          'tl.fromTo("#e-frase-i",{opacity:0,y:26},{opacity:1,y:0,duration:.3,ease:"power3.out"},0.2);'
          'tl.fromTo("#e-bot-i",{opacity:0,scale:.6},{opacity:1,scale:1,duration:.35,ease:"back.out(2)"},0.6);')
    return scene("final", css, corpo, js)


def html_index(cfg, dur_voz, total, tem_cartoes):
    host = lambda cid, st, d, track, kind="graphics", z=1: (
        f'<div id="{cid}" data-composition-id="{cid}" data-composition-src="compositions/{cid}.html" data-start="{st:.2f}" '
        f'data-duration="{d:.2f}" data-track-index="{track}" data-track-kind="{kind}" data-width="1080" data-height="1920" style="z-index:{z}"></div>')
    partes = [host("fundo", 0, dur_voz + 0.3, 1, z=1), host("assinatura", 0, 4, 2, z=3), host("legendas", 0, dur_voz, 3, "captions", z=10),
              host("final", dur_voz, FINAL, 1, z=20)]
    if tem_cartoes:
        partes.append(host("cartoes", 0, dur_voz, 4, z=5))
    return (HEAD.replace("%ESCURA%", cfg["cor_escura"]) + '<body>\n'
            f'<div id="root" data-composition-id="main" data-start="0" data-duration="{total:.2f}" data-width="1080" data-height="1920">\n'
            + "\n".join(partes) +
            f'\n<audio id="voz" class="clip" src="assets/voz.wav" data-start="0" data-duration="{dur_voz:.2f}" data-track-index="6" data-volume="1"></audio>'
            f'\n<audio id="trilha" class="clip" src="assets/trilha-baixa.wav" data-start="0" data-duration="{total:.2f}" data-track-index="7" data-volume="1"></audio>'
            '\n</div>\n<script>window.__timelines["main"] = gsap.timeline({ paused: true });</script>\n</body>\n</html>\n')


# ---------------------------------------------------------------- cartões automáticos
def cartoes_da_instrucao(campos, grupos, dur):
    itens = []
    for parte in (campos.get("CARTÕES") or campos.get("CARTOES") or "").split("|"):
        if parte.strip():
            tit, _, txt = parte.partition("=")
            itens.append((tit.strip(), (txt or tit).strip()) if txt else ("", tit.strip()))
    if campos.get("PREÇO") or campos.get("PRECO"):
        itens.append(("Valor", campos.get("PREÇO") or campos.get("PRECO")))
    for chave, tit in (("ÁREA", "Área"), ("AREA", "Área"), ("QUARTOS", "Quartos"), ("LOCAL", "Onde")):
        if campos.get(chave):
            itens.append((tit, campos[chave]))
    if not itens:
        return []
    itens = itens[:3]
    inicios = [g[0]["start"] for g in grupos if 1.5 < g[0]["start"] < dur - 2.6]
    if not inicios:
        return []
    passo = max(1, len(inicios) // (len(itens) + 1))
    saida = []
    for i, (tit, txt) in enumerate(itens):
        k = min(len(inicios) - 1, passo * (i + 1))
        saida.append({"t": round(inicios[k], 2), "d": 2.4, "titulo": tit, "texto": txt})
    # sem sobreposição
    for a, b in zip(saida, saida[1:]):
        a["d"] = min(a["d"], b["t"] - a["t"] - 0.1)
    return [c for c in saida if c["d"] > 1.0]


# ---------------------------------------------------------------- trilha
def trilha(pasta, dur_voz, total, cuts, cartoes):
    tempos = {"duration": round(total, 2), "final": round(dur_voz, 2),
              "whoosh": [round(t + 0.1, 2) for t in cuts[1:]] + [round(dur_voz, 2)],
              "pop": [round(c["t"] + 0.05, 2) for c in cartoes]}
    tj = os.path.join(pasta, "trilha_tempos.json")
    json.dump(tempos, open(tj, "w"))
    bruta = os.path.join(pasta, "assets", "trilha.wav")
    run([sys.executable, "-m", "sfx", os.path.join(APP, "trilha_cue.py"), "--timeline", tj, "--out", bruta], cwd=MOTION)
    ff("-i", os.path.join(pasta, "assets", "voz.wav"), "-i", bruta, "-filter_complex",
       f"[0:a]apad=whole_dur={total:.2f}[sc];[1:a]volume=-15dB[m];[m][sc]sidechaincompress=threshold=0.03:ratio=4:attack=60:release=600:makeup=1[o]",
       "-map", "[o]", "-ar", "48000", os.path.join(pasta, "assets", "trilha-baixa.wav"))


# ---------------------------------------------------------------- um vídeo
def fazer(projeto, nome, so_preparar=False, campanha="GERAL"):
    P = os.path.join(BASE, projeto)              # projeto: config.json e MARCA
    cfg = json.load(open(os.path.join(P, "config.json"), encoding="utf-8"))
    W = os.path.join(P, campanha)                # campanha: VOZES, VIDEOS, FOTOS, INSTRUÇÃO, PRONTOS
    pasta = os.path.join(PROD, projeto, campanha, nome)
    os.makedirs(os.path.join(pasta, "assets"), exist_ok=True)

    lista = lambda d: sorted(os.listdir(d)) if os.path.isdir(d) else []
    achar = lambda sub, exts: next((os.path.join(W, sub, f) for f in lista(os.path.join(W, sub))
                                     if os.path.splitext(f)[0].lower() == nome.lower() and f.lower().endswith(exts)), None)
    voz_src = achar("VOZES", AUDIO_EXT)
    video_src = achar("VIDEOS", (".mp4", ".mov", ".webm"))
    campos, livre = ler_instrucao(os.path.join(W, "INSTRUÇÃO", nome + ".txt"))
    pedido = re.findall(r"\d+", campos.get("DURAÇÃO", campos.get("DURACAO", "")))
    t0 = time.time()
    if pedido and int(pedido[0]) in FORMATOS:
        alvo = int(pedido[0])
    else:  # escolhe o menor formato (15, 30, 60) em que a fala cabe, aceitando até 10% de aceleração
        bruta = duracao(voz_src or video_src)
        alvo = next((f for f in FORMATOS if bruta <= (f - FINAL) * 1.10 + 1.0), FORMATOS[-1])
    # o vídeo acompanha o tamanho da fala (sem acelerar a voz, sem limite)
    pedido_m = (campos.get("MÚSICA NA VOZ") or campos.get("MUSICA NA VOZ") or "").lower()
    fonte, detectou, aviso_tomada = escolher_tomada(voz_src or video_src, pasta) if voz_src else (video_src, tem_musica(video_src), "")
    musica = pedido_m.startswith("s") or (not pedido_m.startswith("n") and detectou)
    campos["_musica_na_voz"] = musica
    dur_voz, tempo = preparar_voz(fonte, pasta, 99999, musica)
    aviso = aviso_tomada + (" Música de fundo da gravação mantida." if musica else "")
    total = dur_voz + FINAL

    palavras = transcrever(pasta, musica)
    if livre and len(livre.split()) >= 5:   # texto colado pelo autor: legenda com as palavras certas
        certas = alinhar_texto(palavras, livre)
        if certas:
            palavras = certas
    palavras = [w for w in palavras if w["start"] < dur_voz]
    if musica and palavras:   # gravação com música: corta a sobra de música depois da última palavra (some suave)
        fim = min(dur_voz, palavras[-1]["end"] + 1.3)
        if dur_voz - fim > 0.8:
            voz = os.path.join(pasta, "assets", "voz.wav"); tmp = voz.replace(".wav", "-cortada.wav")
            ff("-i", voz, "-af", f"afade=t=out:st={fim - 1.1:.2f}:d=1.1", "-t", f"{fim:.2f}", tmp)
            os.replace(tmp, voz)
            dur_voz = duracao(voz); total = dur_voz + FINAL
    grupos = grupos_legenda(palavras)
    modo = (campos.get("MODO") or cfg.get("modo") or "").lower()
    if not modo.startswith(("rapido", "rápido")):   # Criativo é o padrão; "MODO: rapido" usa o molde antigo
        return fazer_diretor(P, cfg, W, pasta, nome, campos, livre, dur_voz, alvo, tempo, palavras, grupos, voz_src, video_src, t0, aviso, so_preparar)

    pf = os.path.join(W, "FOTOS", nome)
    lista = sorted(os.path.join(pf, f) for f in os.listdir(pf) if f.lower().endswith(FOTO_EXT)) if os.path.isdir(pf) else []
    import estilos
    nome_estilo = estilos.escolher(campos, cfg); E = estilos.ESTILOS[nome_estilo]
    fotos = estilos.preparar_fotos(lista, pasta, E, ff, dims) if lista and not video_src else []
    video = None
    if video_src:
        shutil.copy(video_src, os.path.join(pasta, "assets", "video" + os.path.splitext(video_src)[1].lower()))
        video = "assets/video" + os.path.splitext(video_src)[1].lower()
    cuts = estilos.cortes(grupos, dur_voz, len(fotos), E) if fotos else [0.0]

    cj = os.path.join(pasta, "cartoes.json")
    if os.path.exists(cj):
        cartoes = json.load(open(cj, encoding="utf-8"))
        if tempo != 1.0:  # tempos escritos sobre a fala original
            pass
    else:
        cartoes = cartoes_da_instrucao(campos, grupos, dur_voz)

    logo = os.path.join(P, "MARCA", "logo.png")
    tem_logo = os.path.exists(logo)
    cartao_logo = fundo_da_logo(cfg, logo) if tem_logo else None
    if tem_logo:
        shutil.copy(logo, os.path.join(pasta, "assets", "logo.png"))
    frase = campos.get("FRASE") or cfg["frase_final"]

    props = {"cfg": cfg, "E": E, "total": round(total, 3), "durVoz": round(dur_voz, 3), "final": FINAL, "fotos": fotos, "video": video,
             "cuts": [round(c, 3) for c in cuts], "grupos": grupos_tempo(grupos, dur_voz), "cartoes": cartoes,
             "temLogo": tem_logo, "cartaoLogo": cartao_logo, "frase": frase, "efeitos": efeitos_da_instrucao(campos)}
    json.dump(props, open(os.path.join(pasta, "props.json"), "w", encoding="utf-8"), ensure_ascii=False)
    if musica:   # a gravação já tem música: não põe outra por cima
        ff("-f", "lavfi", "-i", f"anullsrc=r=48000:cl=stereo", "-t", f"{total:.2f}", os.path.join(pasta, "assets", "trilha-baixa.wav"))
    else:
        trilha(pasta, dur_voz, total, cuts, cartoes)
    json.dump({"texto": " ".join(w["text"] for w in palavras), "duracao_voz": round(dur_voz, 2), "aceleracao": round(tempo, 3),
               "grupos": [[g[0]["start"], " ".join(w["text"] for w in g)] for g in grupos], "instrucao": campos, "estilo": nome_estilo, "obs": livre},
              open(os.path.join(pasta, "resumo.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    if so_preparar:
        print(f"[{nome}] preparado em {time.time()-t0:.0f}s ({total:.1f}s de vídeo). {aviso}")
        return
    os.makedirs(os.path.join(W, "PRONTOS"), exist_ok=True)
    out = os.path.join(W, "PRONTOS", nome + ".mp4")
    run(["node", os.path.join(MOTOR, "render.mjs"), os.path.join(pasta, "props.json"), pasta, out], cwd=MOTOR)
    try:
        import diretor
        diretor.salvar_receita(P, {"modo": "rapido", "video": nome, "estilo": nome_estilo, "efeitos": campos.get("EFEITOS", "")})
    except Exception as e:
        print(f"[{nome}] aviso: não guardei a receita do vídeo ({e})")
    try:   # 📋 descrição da postagem (Instagram, TikTok, WhatsApp) + hashtags, ao lado do vídeo
        import legenda
        legenda.gerar(P, W, nome, forcar=True)
    except Exception as e:
        print(f"[{nome}] aviso: sem descrição ({e})")
    print(f"[{nome}] PRONTO: {out} ({total:.1f}s de vídeo, feito em {time.time()-t0:.0f}s, estilo {E['nome']}). {aviso}")


def inicio_da_fala(origem):
    """Quantos segundos de silêncio a gravação tem no começo (o mesmo corte que preparar_voz faz)."""
    r = run(["ffmpeg", "-hide_banner", "-i", origem, "-af", "silencedetect=noise=-40dB:d=0.15", "-f", "null", "-"], check=False)
    ini = re.search(r"silence_start: (-?[\d.]+)", r.stderr)
    fim = re.search(r"silence_end: ([\d.]+)", r.stderr)
    if ini and fim and float(ini.group(1)) <= 0.05:
        return float(fim.group(1))
    return 0.0


def fazer_diretor(P, cfg, W, pasta, nome, campos, livre, dur_voz, alvo, tempo, palavras, grupos, voz_src, video_src, t0, aviso, so_preparar):
    """MODO DIRETOR: o Claude dirige as cenas a partir da fala, das fotos e dos vídeos."""
    import hashlib
    import diretor
    pf = os.path.join(W, "FOTOS", nome)
    arqs = sorted(os.path.join(pf, f) for f in os.listdir(pf)) if os.path.isdir(pf) else []
    midias = diretor.preparar_midias(arqs, pasta, ff)
    fala = None
    if video_src and not voz_src:   # a pessoa gravou em vídeo: o vídeo vira uma mídia sincronizada com a voz
        ofs = inicio_da_fala(video_src)
        ff("-ss", f"{ofs:.3f}", "-i", video_src, "-an", "-vf", f"setpts=PTS/{tempo:.4f},scale='min(1080,iw)':-2",
           "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", os.path.join(pasta, "assets", "fala.mp4"))
        fala = "assets/fala.mp4"
    if midias:
        diretor.folha(midias, pasta, ff)
    c2 = dict(campos); c2["OBS"] = (livre or "")[:600]
    try:
        c2["PERFIL"] = open(os.path.join(P, "perfil.txt"), encoding="utf-8").read().strip()[:800]
    except Exception:
        c2["PERFIL"] = ""
    gp = grupos_legenda(palavras, 10)
    marca = hashlib.md5((" ".join(w["text"] for w in palavras) + "|" + ",".join(m["nome"] for m in midias)).encode("utf-8")).hexdigest()[:12]
    cache = os.path.join(pasta, "plano.json")
    plano, origem = None, "guardado"
    if os.path.exists(cache) and "--novo-plano" not in sys.argv:
        c = json.load(open(cache, encoding="utf-8"))
        # ✏️ plano editado pelo painel vale enquanto a gravação for a mesma (mesma duração)
        if c.get("marca") == marca or (c.get("editado") and abs(float(c.get("dur_voz") or 0) - dur_voz) < 0.3):
            plano = c
            midias = c.get("midias") or midias
    if not plano:
        # 🎲 variar: instrução "VARIAR: sim/não" > config do projeto ("variar") > não (repete o estilo do último vídeo)
        v = (campos.get("VARIAR") or "").strip().lower()
        variar = v.startswith(("s", "y")) if v else bool(cfg.get("variar"))
        t = (campos.get("TROCAR MÚSICA") or campos.get("TROCAR MUSICA") or "").strip().lower()
        trocar = t.startswith(("s", "y")) if t else bool(cfg.get("trocar_musica"))
        receita = diretor.ler_receita(P)
        bruto, origem = diretor.pedir_plano(gp, dur_voz, midias, c2, cfg, pasta, bool(fala), diretor.regra_receita(receita, variar, trocar)), "Claude"
        if not bruto:
            bruto, origem = diretor.plano_reserva(gp, dur_voz, midias + ([{"id": "fala"}] if fala else [])), "reserva"
        midias = diretor.buscar_fotos(bruto, pasta, midias, ff)
        plano = diretor.validar(bruto, dur_voz, midias, bool(fala))
        plano["midias"] = midias
        plano["marca"], plano["origem"] = marca, origem
        plano["variar"] = variar
        plano["letra"] = diretor.escolher_letra(receita, variar, marca, cfg, campos.get("LETRA"))
        if receita and receita.get("faixa"):
            plano["_faixa_evitar" if (variar or trocar) else "_faixa_fixa"] = receita["faixa"]
        json.dump(plano, open(cache, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # 🎨🔊🎵 cores, sons e música: escolha do autor (CORES:/SONS:/MÚSICA: na instrução) ou sorteio que foge dos últimos vídeos
    rec = diretor.ler_receita(P)
    v_ = (campos.get("VARIAR") or "").strip().lower(); var_ = v_.startswith(("s", "y")) if v_ else bool(cfg.get("variar"))
    t_ = (campos.get("TROCAR MÚSICA") or campos.get("TROCAR MUSICA") or "").strip().lower(); troc_ = t_.startswith(("s", "y")) if t_ else bool(cfg.get("trocar_musica"))
    sortear = lambda x: diretor._sem(x) in ("", "sortear", "aleatorio", "aleatoria")
    ped_c, ped_s, ped_m = campos.get("CORES") or "", campos.get("SONS") or "", campos.get("MÚSICA") or campos.get("MUSICA") or ""
    mudou = False
    pal = diretor.escolher_paleta(rec, var_, ped_c) if not sortear(ped_c) or not plano.get("paleta") else plano["paleta"]
    if pal != plano.get("paleta"):
        plano["paleta"] = pal; plano["letra"] = dict(plano.get("letra") or {}, cor=diretor.cor_da_paleta(pal)); mudou = True
    kit = diretor.escolher_sons(rec, var_, ped_s) if not sortear(ped_s) or not plano.get("sons") else plano["sons"]
    if kit != plano.get("sons"):
        plano["sons"] = kit; mudou = True
    if not campos.get("_musica_na_voz"):
        tem = plano.get("faixa") and os.path.exists(plano["faixa"])
        fx = diretor.escolher_faixa(plano.get("musica", "calma"), rec, var_, ped_m) if not sortear(ped_m) else \
            (plano["faixa"] if tem else diretor.escolher_faixa(plano.get("musica", "calma"), rec, var_, "", troc_))
        if fx and fx != plano.get("faixa"):
            plano["faixa"] = fx; mudou = True
    if mudou:
        json.dump(plano, open(cache, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    plano = diretor.encurtar_final(plano, dur_voz, midias, [w["start"] for i, w in enumerate(palavras) if i and palavras[i - 1]["text"].rstrip().endswith((".", "?", "!", ","))])
    fin = 3.0   # encerramento curto: mais que isso parece vídeo travado
    total = dur_voz + fin
    logo = os.path.join(P, "MARCA", "logo.png"); foto = os.path.join(P, "MARCA", "foto.jpg")
    if os.path.exists(logo): shutil.copy(logo, os.path.join(pasta, "assets", "logo.png"))
    if os.path.exists(foto): shutil.copy(foto, os.path.join(pasta, "assets", "foto.jpg"))
    props = {"total": round(total, 3), "durVoz": round(dur_voz, 3), "finalEm": plano["final_em"], "clima": plano["clima"], "cfg": cfg,
             "temLogo": os.path.exists(logo), "temFoto": os.path.exists(foto), "midias": [{k: m[k] for k in ("id", "src", "tipo")} for m in midias],
             "cenas": plano["cenas"], "grupos": grupos_tempo(grupos, dur_voz), "fala": fala,
             "finalTexto": plano.get("final_texto") or campos.get("FRASE") or cfg.get("frase_final", ""), "letra": plano.get("letra")}
    json.dump(props, open(os.path.join(pasta, "props.json"), "w", encoding="utf-8"), ensure_ascii=False)
    diretor.trilha(pasta, plano, total, run, ff, MOTION, campos.get("_musica_na_voz"))
    json.dump({"texto": " ".join(w["text"] for w in palavras), "duracao_voz": round(dur_voz, 2), "aceleracao": round(tempo, 3), "modo": "diretor",
               "plano": origem, "musica_na_voz": bool(campos.get("_musica_na_voz")), "cenas": [f"{c['de']:.1f}-{c['ate']:.1f} {c['tipo']}" for c in plano["cenas"]], "instrucao": campos},
              open(os.path.join(pasta, "resumo.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if so_preparar:
        print(f"[{nome}] preparado em {time.time()-t0:.0f}s ({total:.1f}s de vídeo, plano {origem}). {aviso}")
        return
    os.makedirs(os.path.join(W, "PRONTOS"), exist_ok=True)
    out = os.path.join(W, "PRONTOS", nome + ".mp4")
    run(["node", os.path.join(MOTOR, "render.mjs"), os.path.join(pasta, "props.json"), pasta, out, "Diretor"], cwd=MOTOR)
    try:
        diretor.salvar_receita(P, diretor.receita_do_plano(nome, plano, plano.get("_faixa")))
    except Exception as e:
        print(f"[{nome}] aviso: não guardei a receita do vídeo ({e})")
    try:   # 📋 descrição da postagem (Instagram, TikTok, WhatsApp) + hashtags, ao lado do vídeo
        import legenda
        legenda.gerar(P, W, nome, forcar=True)
    except Exception as e:
        print(f"[{nome}] aviso: sem descrição ({e})")
    print(f"[{nome}] PRONTO: {out} ({total:.1f}s de vídeo, feito em {time.time()-t0:.0f}s, modo Diretor, {len(plano['cenas'])} cenas, plano {origem}). {aviso}")


def campanhas(projeto):
    P = os.path.join(BASE, projeto)
    return sorted(d for d in os.listdir(P) if os.path.isdir(os.path.join(P, d))
                  and d not in ("VOZES", "VIDEOS", "FOTOS", "INSTRUÇÃO", "PRONTOS", "MARCA"))


def pendentes(projeto, campanha):
    W = os.path.join(BASE, projeto, campanha)
    nomes = set()
    for sub in ("VOZES", "VIDEOS"):
        d = os.path.join(W, sub)
        if os.path.isdir(d):
            nomes |= {os.path.splitext(f)[0] for f in os.listdir(d) if f.lower().endswith(AUDIO_EXT)}
    pr = os.path.join(W, "PRONTOS")
    prontos = {os.path.splitext(f)[0].lower() for f in os.listdir(pr)} if os.path.isdir(pr) else set()
    return sorted(n for n in nomes if n.lower() not in prontos)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    so = "--so-preparar" in sys.argv
    camp = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--campanha=")), None)
    projetos = [args[0]] if args else [d for d in sorted(os.listdir(BASE)) if os.path.exists(os.path.join(BASE, d, "config.json"))]
    for pj in projetos:
        for cp in ([camp] if camp else campanhas(pj)):
            nomes = [args[1]] if len(args) > 1 else pendentes(pj, cp)
            if not nomes:
                print(f"{pj} / {cp}: nada novo.")
            for n in nomes:
                try:
                    fazer(pj, n, so, cp)
                except Exception as e:
                    print(f"[{n}] ERRO: {e}")
