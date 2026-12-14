"""MODO DIRETOR: prepara as mídias, pede ao Claude o plano de cenas (com plano de reserva), compõe a trilha a partir do plano.
Usado por estudio.py quando a instrução tem "MODO: criativo"."""
import sys, json, os, re, shutil, subprocess, time

APP = os.path.dirname(os.path.abspath(__file__))
FOTO_EXT = (".jpg", ".jpeg", ".png", ".webp")
VIDEO_EXT = (".mp4", ".mov", ".webm", ".m4v")
TIPOS = ["batida", "silencio", "iris", "foto", "video", "gigante", "sol", "opcoes", "cartoes3d", "numero", "lista", "mapa", "grafico", "comparar", "passos"]


# ---------------------------------------------------------------- mídias
def preparar_midias(arquivos, pasta, ff):
    os.makedirs(os.path.join(pasta, "assets", "m"), exist_ok=True)
    midias, nf, nv = [], 0, 0
    for a in arquivos:
        ext = os.path.splitext(a)[1].lower()
        if ext in FOTO_EXT:
            nf += 1; mid = f"f{nf}"; dest = f"assets/m/{mid}.jpg"
            ff("-i", a, "-vf", "scale='min(1600,iw)':-2", "-q:v", "3", os.path.join(pasta, dest))
            midias.append({"id": mid, "src": dest, "tipo": "foto", "nome": os.path.basename(a)})
        elif ext in VIDEO_EXT:
            nv += 1; mid = f"v{nv}"; dest = f"assets/m/{mid}.mp4"
            ff("-i", a, "-an", "-vf", "scale='min(1080,iw)':-2", "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", os.path.join(pasta, dest))
            midias.append({"id": mid, "src": dest, "tipo": "video", "nome": os.path.basename(a)})
    return midias


def folha(midias, pasta, ff):
    """Folha de contato numerada para o Claude ver as mídias de uma vez (uma imagem só = barato)."""
    from PIL import Image, ImageDraw
    W, H = 300, 380
    cols = 4
    lin = (len(midias) + cols - 1) // cols
    im = Image.new("RGB", (W * cols, H * max(1, lin)), "black")
    for i, m in enumerate(midias):
        src = os.path.join(pasta, m["src"])
        if m["tipo"] == "video":
            q = os.path.join(pasta, "assets", "m", m["id"] + "-quadro.jpg")
            ff("-ss", "1", "-i", src, "-frames:v", "1", q)
            src = q
        try:
            a = Image.open(src).convert("RGB")
            a.thumbnail((W, H - 40))
            im.paste(a, ((i % cols) * W + (W - a.width) // 2, (i // cols) * H + 40))
        except Exception:
            pass
        ImageDraw.Draw(im).text(((i % cols) * W + 8, (i // cols) * H + 8), f"{m['id']}  ({'VÍDEO' if m['tipo'] == 'video' else 'foto'})", fill="yellow")
    caminho = os.path.join(pasta, "midias.jpg")
    im.save(caminho, quality=82)
    return caminho


# ---------------------------------------------------------------- plano pelo Claude
CATALOGO = """
- batida: palavras curtas batendo na tela com tremor e falha (tom frio, cortes secos, relógio correndo). Para RETRATAR UM PROBLEMA/rotina/estresse. Campos: midias [2-3 ids], palavras [3-6 palavras curtas]. Duração 2.5-4 s. No máximo 1 por vídeo, de preferência no começo.
- silencio: tela preta com uma frase. Para pausa dramática/virada. Campos: texto (até 5 palavras). 1-2 s. No máximo 1.
- iris: círculo de luz dourada abre revelando a imagem. Para a VIRADA/revelação. Campos: midia, texto, texto2 (opcionais). 2.5-4 s.
- foto: imagem em tela cheia com câmera viva. Campos: midia, texto e/ou texto2 (opcionais, curtos), posicao (alto|centro|baixo), entrada (fade|chicote|zoom|subida|cortina). 1.8-4 s. A cena mais comum.
- video: igual à foto, mas com um VÍDEO (id v1, v2… ou "fala" = a pessoa falando, se existir). Campos: midia, texto.
- gigante: uma palavra-chave ENORME letra por letra. Campos: midia, texto (rótulo pequeno acima, opcional), texto2 (a palavra, até 12 letras), desenho ("raizes" para raízes douradas crescendo, ou omitir). 2.5-3.5 s. No máximo 1.
- sol: raios de sol girando e reflexos de lente sobre a imagem (use foto com céu/pôr do sol/campo aberto). Campos: midia, texto (curto), texto2 (1-2 palavras, dourado). 2.5-4 s. No máximo 1.
- opcoes: 2-4 imagens em giros rápidos, cada uma com um rótulo grande. Campos: midias [ids], itens [rótulos de 1-2 palavras, mesmo número], texto (título opcional). ~1.4 s por imagem.
- cartoes3d: 2-3 fotos viram no ar como cartas, com rótulo. Campos: midias [2-3 ids], itens [rótulos curtos], texto, texto2. 3-4 s.
- numero: um número que conta na tela. SÓ se a fala citar um número (área, preço, prazo, quantidade). Campos: midia (fundo), valor (número), prefixo (ex "R$"), sufixo (ex "hectares"), texto (rótulo pequeno), texto2 (frase curta). 2.5-3.5 s.
- lista: itens entrando com um visto. Para enumerações (documentos, vantagens, passos). Campos: midia (fundo), texto (título), itens [2-5 itens curtos]. 3-5 s.
- mapa: SÓ para cidades do ESPÍRITO SANTO (o único mapa disponível) — o mapa do ES se desenha, a câmera voa até a cidade, um alfinete cai e uma linha vai até outra cidade com a distância. Use quando a fala citar uma CIDADE/região/localização ("em Castelo", "perto de Vitória", "no interior do ES"). Campos: cidade (nome de um município do ES), destino (outra cidade do ES para mostrar a distância; padrão Vitória; "" para não mostrar), texto, texto2, midia (opcional, fundo). 3.5-5 s. No máximo 1.
- grafico: barras que crescem com os valores contando. SÓ com números que a fala ou as observações dão (nunca invente números). Campos: itens [2-5 rótulos], valores [números, mesma quantidade], prefixo, sufixo, texto (título), texto2, midia (fundo). 3.5-5 s.
- comparar: ANTES × DEPOIS — duas imagens com uma cortina deslizando entre elas. Para contraste (cidade × campo, reformado, problema × solução). Campos: midias [antes, depois], itens [rótulo antes, rótulo depois], texto. 3.5-5 s.
- passos: passo a passo numerado (1, 2, 3…) ligado por uma linha. Para COMO FAZER algo (comprar, financiar, documentar). Campos: itens [2-4 passos curtos], texto (título), midia (fundo). 3.5-5 s.
Todas as cenas aceitam "emoji": um emoji que salta na tela (🏡 🌳 ☕ 💰 📍 😍 ✅ 🔑 🐄 ☀️…) — use em 2 a 4 cenas, combinando com a fala, nunca dois seguidos iguais.
Todas as cenas que mostram imagem aceitam "buscar": "busca em INGLÊS" (2-4 palavras, ex. "coffee farm sunrise") quando NENHUMA mídia da lista combina com a fala daquele momento — o estúdio busca fotos e vídeos profissionais grátis (Pexels e Pixabay) e escolhe o mais bonito. Escreva buscas que rendem imagem de anúncio bonita (ex. "farmhouse porch golden hour", "misty mountains sunrise", "coffee cup morning window"). Use em no máximo 4 cenas; prefira as mídias do autor.
Todas as cenas aceitam "luz": true (clarão de luz quente ao entrar) — use em 1 a 3 viradas emocionais."""


# ---------------------------------------------------------------- receita do último vídeo (🎲 variar ou repetir o estilo)
def ler_receita(P):
    try:
        return json.load(open(os.path.join(P, "ultima-receita.json"), encoding="utf-8"))
    except Exception:
        return None


def salvar_receita(P, dados):
    import datetime
    dados = dict(dados, data=datetime.datetime.now().strftime("%d/%m/%Y %H:%M"))
    hist = list((ler_receita(P) or {}).get("historico") or [])
    if dados.get("modo") == "criativo":
        hist.append({"video": dados.get("video"), "faixa": dados.get("faixa") or "", "cor": (dados.get("letra") or {}).get("cor"),
                     "paleta": dados.get("paleta"), "sons": dados.get("sons")})
    dados["historico"] = hist[-6:]
    json.dump(dados, open(os.path.join(P, "ultima-receita.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


LETRAS = {"par": ["classico", "moderno", "elegante", "impacto", "revista", "aconchego"],
          "caixa": ["livre", "tarja", "vidro", "linha", "etiqueta"],
          "legenda": ["sombra", "caixa", "contorno", "pilula", "faixa"],
          "tam": [0.9, 1.0, 1.1]}
CORES_EXTRA = ["#f3c46b", "#ffd166", "#7dd3fc", "#f4a261", "#86efac", "#f9a8d4", "#ffffff"]


# ---------------------------------------------------------------- 🎨 cores, 🔊 sons e 🎵 música: sorteio de verdade (foge dos últimos vídeos) ou escolha do autor
PALETAS = {"dourado": "#f3c46b", "terracota": "#e07a5f", "verde-mata": "#52b788", "azul-ceu": "#5fa8d3", "por-do-sol": "#f28482",
           "lavanda": "#b8a1e3", "turquesa": "#2ec4b6", "coral": "#ff7f51", "limao": "#c5e063", "branco": "#ffffff"}
KITS_SOM = ["classico", "cristal", "grave", "suave", "vento", "madeira"]


def _sem(x):
    import unicodedata
    return unicodedata.normalize("NFD", str(x or "")).encode("ascii", "ignore").decode().lower().strip()


def _sortear(opcoes, evitar):
    import random
    boas = [o for o in opcoes if o not in evitar] or [o for o in opcoes if o != (evitar[-1] if evitar else None)] or opcoes
    return random.choice(boas)


def escolher_paleta(receita, variar, pedido="", cfg=None):
    """CORES: <paleta> na instrução escolhe; senão sorteia uma que não saiu nos últimos 4 vídeos (variar desligado = repete a última)."""
    p = _sem(pedido).replace(" ", "-")
    if p in PALETAS:
        return p
    if p.startswith("#") and len(p) == 7:
        return p
    hist = (receita or {}).get("historico") or []
    ultimas = [h.get("paleta") for h in hist if h.get("paleta")]
    if not variar and ultimas and p not in ("sortear", "aleatorio", "aleatoria"):
        return ultimas[-1]
    return _sortear(list(PALETAS), ultimas[-4:])


def cor_da_paleta(paleta):
    return paleta if str(paleta).startswith("#") else PALETAS.get(paleta, "#f3c46b")


def escolher_sons(receita, variar, pedido=""):
    p = _sem(pedido)
    if p in KITS_SOM:
        return p
    ultimos = [h.get("sons") for h in ((receita or {}).get("historico") or []) if h.get("sons")]
    if not variar and ultimos and p not in ("sortear", "aleatorio", "aleatoria"):
        return ultimos[-1]
    return _sortear(KITS_SOM, ultimos[-3:])


def faixas(clima=None):
    """Músicas da biblioteca MUSICAS/<clima>/ (qualquer mp3/wav/ogg/m4a que o autor puser lá entra no sorteio)."""
    raiz = os.path.join(BASE, "MUSICAS")
    out = []
    for d in sorted(os.listdir(raiz)) if os.path.isdir(raiz) else []:
        if clima and d != clima or not os.path.isdir(os.path.join(raiz, d)):
            continue
        out += [os.path.join(raiz, d, f) for f in sorted(os.listdir(os.path.join(raiz, d))) if f.lower().endswith((".mp3", ".wav", ".ogg", ".m4a"))]
    return out


def escolher_faixa(clima, receita, variar, pedido="", trocar=False, evitar_extra=()):
    """MÚSICA: <clima>/<arquivo> ou só <arquivo> ou <clima> na instrução; senão sorteia no clima uma faixa fora das últimas 4."""
    p = (pedido or "").strip()
    todas = faixas()
    if p and _sem(p) not in ("sortear", "aleatorio", "aleatoria"):
        alvo = _sem(p).replace("\\", "/")
        achou = [f for f in todas if _sem(os.path.relpath(f, os.path.join(BASE, "MUSICAS"))).replace("\\", "/") == alvo
                 or _sem(os.path.splitext(os.path.basename(f))[0]) == _sem(os.path.splitext(os.path.basename(p))[0])]
        if achou:
            return achou[0]
        if _sem(p) in ("calma", "alegre", "emocionante", "suspense"):
            clima = _sem(p)
    hist = [h.get("faixa") for h in ((receita or {}).get("historico") or []) if h.get("faixa")]
    if not hist and (receita or {}).get("faixa"):
        hist = [receita["faixa"]]
    norm = lambda x: os.path.normcase(os.path.abspath(x)) if x else x
    if not variar and not trocar and hist and os.path.exists(hist[-1]) and not p:
        return hist[-1]
    ops = faixas(clima) or todas
    if not ops:
        return None
    ev = [norm(x) for x in list(hist[-4:]) + list(evitar_extra)]
    import random
    boas = [f for f in ops if norm(f) not in ev] or [f for f in todas if norm(f) not in ev] or ops
    return random.choice(boas)


def escolher_letra(receita, variar, semente, cfg, pedido=""):
    """🔤 visual dos textos: fontes, caixa das frases, legenda, cor e tamanho.
    Variar desligado = repete o do último vídeo; ligado = sorteia, sempre diferente do último em fontes, caixa e legenda.
    pedido = instrução "LETRA: elegante" (força o par de fontes)."""
    import random
    ultima = (receita or {}).get("letra") or {}
    if not variar:   # repetir: o do último vídeo; sem histórico, o visual clássico de sempre
        l = dict(ultima) or {"par": "classico", "caixa": "livre", "legenda": "sombra", "tam": 1.0}
    else:
        rnd = random.Random(semente)
        cores = [c for c in [cfg.get("cor_destaque")] + CORES_EXTRA if c]
        l = {}
        for k, ops in list(LETRAS.items()) + [("cor", list(dict.fromkeys(cores)))]:
            ops = [o for o in ops if o != ultima.get(k)] or ops
            l[k] = rnd.choice(ops)
    pedido = (pedido or "").strip().lower()
    if pedido in LETRAS["par"]:
        l["par"] = pedido
    return l


def receita_do_plano(nome, plano, faixa):
    cenas = plano.get("cenas", [])
    return {"modo": "criativo", "video": nome, "clima": plano.get("clima"), "musica": plano.get("musica"), "letra": plano.get("letra"),
            "paleta": plano.get("paleta"), "sons": plano.get("sons"),
            "faixa": faixa or "", "tipos": [c.get("tipo") for c in cenas],
            "entradas": [c.get("entrada") for c in cenas if c.get("entrada")],
            "emojis": sum(1 for c in cenas if c.get("emoji")), "luz": sum(1 for c in cenas if c.get("luz"))}


def regra_receita(receita, variar, trocar_musica=False):
    """Texto extra para o pedido do plano: repetir o estilo do último vídeo ou fugir dele."""
    if not receita or receita.get("modo") != "criativo" or not receita.get("tipos"):
        return ""
    tipos = receita["tipos"]
    seq = " → ".join(tipos)
    if variar:
        return f"""
10. FAÇA DIFERENTE DO ÚLTIMO VÍDEO ("{receita.get('video','')}"). Ele usou: abertura com "{tipos[0]}", música "{receita.get('musica')}", sequência {seq}{(', entradas ' + ', '.join(sorted(set(receita.get('entradas') or [])))) if receita.get('entradas') else ''}.
   Agora: abra com OUTRO tipo de cena, mude a ordem e a mistura de cenas (use tipos que ele não usou, se combinarem com a fala), use outras entradas e, se combinar com o sentimento da fala, outro clima de música. O vídeo tem que parecer novo para quem viu o anterior."""
    return f"""
10. MANTENHA O MESMO ESTILO DO ÚLTIMO VÍDEO ("{receita.get('video','')}"), que o autor aprovou: abra com "{tipos[0]}", {('OUTRA música (escolha o clima que combinar com esta fala; o último foi "' + str(receita.get('musica')) + '")') if trocar_musica else ('mesma música (clima "' + str(receita.get('musica')) + '")')}, mesmo clima de cor ("{receita.get('clima')}"), mesmo ritmo e a mesma estrutura de cenas — sequência {seq} — adaptada ao tamanho e ao conteúdo desta fala{(', com as mesmas entradas (' + ', '.join(sorted(set(receita.get('entradas') or []))) + ')') if receita.get('entradas') else ''}, cerca de {receita.get('emojis', 0)} emojis e {receita.get('luz', 0)} clarões de luz.
   Troque SÓ o conteúdo (textos, imagens, buscas, números) para combinar com esta nova fala."""


def pedir_plano(grupos, dur_voz, midias, campos, cfg, pasta, tem_fala, extra=""):
    claude = shutil.which("claude") or shutil.which("claude.cmd")
    if not claude:
        return None
    falas = "\n".join(f"[{g[0]['start']:.2f}–{g[-1]['end']:.2f}] {' '.join(w['text'] for w in g)}" for g in grupos)
    lista_m = "\n".join(f"- {m['id']} ({m['tipo']}): arquivo \"{m['nome']}\"" for m in midias) + ("\n- fala (vídeo): a pessoa falando para a câmera" if tem_fala else "")
    prompt = f"""Você é diretor de vídeos curtos verticais (Reels/TikTok) de alto impacto. Monte o PLANO DE CENAS deste vídeo.

QUEM FAZ O VÍDEO (perfil do autor): {campos.get('PERFIL', '') or 'não informado'}

FALA GRAVADA (com o tempo de cada trecho, em segundos; a fala dura {dur_voz:.2f} s):
{falas}

{("MÍDIAS DISPONÍVEIS (veja a folha de contato em " + os.path.join(pasta, 'midias.jpg') + " com a ferramenta Read para saber o que cada uma mostra):" + chr(10) + lista_m) if midias or tem_fala else "O AUTOR NÃO MANDOU FOTOS: use \"buscar\" (em inglês) em TODAS as cenas que mostram imagem, com buscas variadas e bem específicas (combinando com o assunto da fala e com o perfil do autor). Para cenas com várias imagens (opcoes, cartoes3d, comparar, batida) use foto/mapa/lista/passos/numero/grafico no lugar."}

TEMA/OBJETIVO: {campos.get('TEMA', '')} — {campos.get('OBJETIVO', '')}
OBSERVAÇÕES DO AUTOR: {campos.get('OBS', '')}
{('PEDIDO DO AUTOR (prioridade máxima: siga à risca o que ele pediu sobre cortes, transições, quando mostrar cada mídia ou a pessoa falando, clima e música; as regras abaixo valem só no que o pedido não disser): ' + campos['PEDIDO']) if campos.get('PEDIDO') else ''}

BIBLIOTECA DE CENAS (use só estes tipos):
{CATALOGO}

REGRAS DE DIREÇÃO:
1. As cenas cobrem de 0 até "final_em" sem buracos, em ordem; troque de cena nos fins de frase (use os tempos acima).
2. Gancho nos 2 primeiros segundos: a 1ª cena tem que prender (batida, iris, gigante ou foto com entrada forte).
3. Ritmo variado: alterne cenas curtas e longas e tipos diferentes; nunca o mesmo tipo duas vezes seguidas (exceto foto com entradas diferentes).
4. A imagem tem que combinar com o que está sendo dito naquele momento e com o SENTIMENTO da frase: nunca use uma imagem de sentimento oposto (ex.: pessoa estressada para falar de qualidade de vida); imagens de problema só em cena 'batida' ou quando a fala cita o problema. Use cada mídia pelo menos uma vez se der; pode repetir.
5. Textos na tela: no máximo 5 palavras, em português, sem repetir a legenda inteira (a fala já aparece como legenda embaixo). Muitas cenas podem ficar sem texto.
6. "final_em": o começo da ÚLTIMA frase de convite (ex.: "me chama", "segue o perfil"), no máximo ~2 s antes do fim da fala ({dur_voz:.2f}); a apresentação "eu sou…" vem ANTES, em cenas normais. Sem convite: {dur_voz:.2f}. Nunca antes de {dur_voz * 0.6:.2f}.
7. "final_texto": frase curta para a tela final (até 7 palavras), ligada ao tema (ex.: "Se esse é o seu sonho, fale com").
8. "musica": um destes climas para a música de fundo: "calma", "alegre", "emocionante", "suspense".
9. "clima": "quente" (sonho, campo, família), "neutro" (explicativo) ou "frio" (só se o vídeo inteiro for sobre problema).{extra}

Responda SÓ com o JSON, sem comentários:
{{"clima": "...", "musica": "...", "final_em": 0.0, "final_texto": "...", "cenas": [{{"tipo": "...", "de": 0.0, "ate": 0.0, ...campos do tipo}}]}}"""
    try:
        r = subprocess.run([claude, "-p", "--model", "sonnet", "--output-format", "json", "--max-turns", "4", "--allowedTools", "Read"],
                           input=prompt, capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=pasta, timeout=300)
        txt = str(json.loads(r.stdout).get("result", ""))
        plano = json.loads(txt[txt.index("{"): txt.rindex("}") + 1])
        json.dump({"pedido": prompt, "resposta": plano}, open(os.path.join(pasta, "plano-claude.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        return plano
    except Exception as e:
        open(os.path.join(pasta, "plano-erro.txt"), "w", encoding="utf-8").write(repr(e))
        return None


# ---------------------------------------------------------------- plano de reserva (sem Claude)
def plano_reserva(grupos, dur_voz, midias):
    fotos = [m["id"] for m in midias] or []
    cenas, ini, k = [], 0.0, 0
    fins = [g[-1]["end"] for g in grupos] + [dur_voz]
    alvo = 2.8
    for f in fins:
        if f - ini >= alvo or f >= dur_voz - 0.01:
            cenas.append({"de": ini, "ate": f}); ini = f
    seq = ["iris", "foto", "foto", "gigante", "foto", "sol", "foto", "foto"]
    longa = max((w["text"].strip(".,!?;:") for g in grupos for w in g), key=len, default="")
    for i, c in enumerate(cenas):
        c["tipo"] = seq[i % len(seq)] if i < len(cenas) - 1 or len(cenas) == 1 else "foto"
        c["midia"] = fotos[k % len(fotos)] if fotos else None
        if not fotos:   # sem fotos do autor (e sem Claude): busca fotos grátis bonitas e neutras
            c["buscar"] = ["golden hour landscape", "cozy home interior", "people smiling outdoors", "city skyline sunset", "coffee cup morning window", "nature sunrise", "hands working closeup", "happy family"][k % 8]
            c["tipo"] = "foto" if c["tipo"] in ("opcoes",) else c["tipo"]
        k += 1
        if c["tipo"] == "gigante":
            c["texto2"] = longa[:12]
    if len(fotos) >= 3 and len(cenas) >= 4:
        c = cenas[-1]; c["tipo"] = "opcoes"; c["midias"] = fotos[-3:]; c["itens"] = []
    return {"clima": "quente", "final_em": dur_voz, "final_texto": "", "cenas": cenas}


# ---------------------------------------------------------------- conferência do plano
def validar(plano, dur_voz, midias, tem_fala):
    ids = [m["id"] for m in midias] + (["fala"] if tem_fala else [])
    if not ids:
        raise RuntimeError("o vídeo precisa de pelo menos uma foto ou vídeo")
    fe = float(plano.get("final_em") or dur_voz)
    fe = min(dur_voz, max(dur_voz * 0.6, fe))
    cenas = []
    for c in sorted(plano.get("cenas") or [], key=lambda x: float(x.get("de", 0))):
        if c.get("tipo") not in TIPOS:
            c["tipo"] = "foto"
        try:
            c["de"], c["ate"] = float(c["de"]), float(c["ate"])
        except Exception:
            continue
        if c["de"] >= fe - 0.3:
            continue
        cenas.append(c)
    if not cenas:
        raise RuntimeError("plano vazio")
    # sem buracos: cada cena vai até o começo da seguinte; primeira começa em 0; última vai até o final
    cenas[0]["de"] = 0.0
    for a, b in zip(cenas, cenas[1:]):
        a["ate"] = b["de"]
    cenas[-1]["ate"] = fe
    # junta cenas curtas demais
    boas = []
    for c in cenas:
        if boas and c["ate"] - c["de"] < 0.9:
            boas[-1]["ate"] = c["ate"]
        else:
            boas.append(c)
    k = 0
    for c in boas:
        def ok(x):
            nonlocal k
            if x in ids:
                return x
            k += 1
            return ids[(k - 1) % len(ids)]
        if c["tipo"] in ("batida", "opcoes", "cartoes3d"):
            ms = [ok(x) for x in (c.get("midias") or [c.get("midia")])] or [ok(None)]
            c["midias"] = ms[:4]
        if c["tipo"] != "silencio":
            c["midia"] = ok(c.get("midia") or (c.get("midias") or [None])[0])
        for campo in ("texto", "texto2"):
            if c.get(campo):
                c[campo] = " ".join(str(c[campo]).split()[:8])
        if c["tipo"] == "numero":
            try:
                c["valor"] = float(str(c.get("valor", 0)).replace(".", "").replace(",", "."))
            except Exception:
                c["tipo"] = "foto"
        if c["tipo"] == "grafico":
            try:
                c["valores"] = [float(str(v).replace(".", "").replace(",", ".")) if isinstance(v, str) else float(v) for v in (c.get("valores") or [])]
            except Exception:
                c["valores"] = []
            n = min(len(c.get("itens") or []), len(c["valores"]))
            if n < 2:
                c["tipo"] = "foto"
            else:
                c["itens"], c["valores"] = c["itens"][:n], c["valores"][:n]
        if c["tipo"] == "comparar":
            ms = [ok(x) for x in (c.get("midias") or [c.get("midia")])]
            c["midias"] = (ms + [ok(None)])[:2]
        if c.get("emoji"):
            c["emoji"] = str(c["emoji"]).strip()[:4]
        if c["tipo"] in ("opcoes", "cartoes3d", "lista", "passos", "comparar"):
            c["itens"] = [str(x)[:28] for x in (c.get("itens") or [])]
    return {"musica": plano.get("musica") if plano.get("musica") in ("calma", "alegre", "emocionante", "suspense") else "calma",
            "clima": plano.get("clima") if plano.get("clima") in ("quente", "neutro", "frio") else "quente",
            "final_em": round(fe, 3), "final_texto": str(plano.get("final_texto") or "")[:60], "cenas": boas}


# ---------------------------------------------------------------- trilha a partir do plano
def eventos_som(plano, total):
    ev = []
    put = lambda t, s, **kw: ev.append({"t": round(t, 3), "s": s, **kw})
    inicio = 0.0
    for i, c in enumerate(plano["cenas"]):
        de, ate, tp = c["de"], c["ate"], c["tipo"]
        if tp == "batida":
            n = len(c.get("palavras") or (c.get("texto") or "x").split())
            for j in range(n):
                put(de + j * (ate - de) / max(1, n), "falha")
            put(de, "tique", ate=ate)
            if i == 0:
                inicio = ate
            put(ate, "impacto")
        elif tp == "silencio":
            if i <= 1:
                inicio = ate
        elif tp == "iris":
            put(de - 0.85, "subida", dur=0.85); put(de, "brilho")
        elif tp == "gigante":
            n = len(c.get("texto2") or c.get("texto") or "")
            put(de, "whoosh_desce")
            for j in range(min(n, 12)):
                put(de + .7 + j * .055, "letra", j=j)
            if c.get("desenho") == "raizes":
                put(de + 1.0, "risco")
        elif tp == "sol":
            put(de, "whoosh_longo"); put(de + .95, "brilho")
        elif tp in ("opcoes", "cartoes3d"):
            n = len(c.get("midias") or [1])
            for j in range(n):
                tt = de + j * (ate - de) / n if tp == "opcoes" else de + .3 + j * .45
                put(tt - 0.05, "chicote", j=j); put(tt + .12, "pop", j=j)
        elif tp == "mapa":
            put(de, "whoosh_longo"); put(de + 1.0, "whoosh_desce"); put(de + 1.7, "queda"); put(de + 2.25, "pop", j=2)
            if c.get("destino") != "":
                put(de + 2.3, "subida", dur=.9); put(de + 3.2, "pop", j=4)
        elif tp == "grafico":
            for j in range(len(c.get("itens") or [])):
                put(de + .4 + j * .35, "whoosh_sobe"); put(de + .4 + j * .35, "contagem", ate=de + 1.3 + j * .35)
        elif tp == "comparar":
            meio = de + (ate - de) * .45
            put(meio - .4, "whoosh_longo"); put(meio + .6, "brilho")
        elif tp == "passos":
            n = len(c.get("itens") or [])
            passo = min(1.0, (ate - de - .9) / max(1, n))
            for j in range(n):
                put(de + .5 + j * passo, "pop", j=j); put(de + .55 + j * passo, "click")
        elif tp == "numero":
            put(de + .2, "pop", j=0); put(de + .3, "contagem", ate=de + .3 + min(1.6, (ate - de) * .5))
        elif tp == "lista":
            n = len(c.get("itens") or [])
            passo = min(.9, (ate - de - .8) / max(1, n))
            for j in range(n):
                put(de + .5 + j * passo, "pop", j=j); put(de + .75 + j * passo, "click")
        else:  # foto / video
            ent = c.get("entrada") or ["fade", "chicote", "zoom", "subida", "cortina"][i % 5]
            if i > 0:
                put(de - 0.06, {"chicote": "chicote", "zoom": "whoosh_desce", "subida": "whoosh_sobe", "cortina": "whoosh_sobe"}.get(ent, "whoosh_suave"), j=i)
        if c.get("luz"):
            put(de - .2, "brilho")
        if c.get("emoji"):
            put(de + .45, "pop", j=3)
    fe = plano["final_em"]
    put(fe, "final"); put(fe + 1.0, "pop", j=1); put(fe + 2.2, "pop", j=3); put(fe + 2.25, "brilho")
    return {"duration": round(total, 2), "final": round(fe, 2), "inicio": round(inicio, 2), "clima": plano["clima"], "eventos": ev}


def trilha(pasta, plano, total, run, ff, motion, musica_na_voz=False):
    tl = eventos_som(plano, total)
    tl["kit"] = plano.get("sons") or "classico"
    escolhida = plano.get("faixa") if plano.get("faixa") and os.path.exists(plano["faixa"]) else None
    faixa = None if musica_na_voz else (escolhida or escolher_musica(plano.get("musica", "calma"), plano.get("marca", pasta), plano.get("_faixa_fixa"), plano.get("_faixa_evitar")))
    plano["_faixa"] = faixa
    tl["sem_musica"] = bool(faixa) or bool(musica_na_voz)
    tj = os.path.join(pasta, "trilha_tempos.json")
    json.dump(tl, open(tj, "w"))
    bruta = os.path.join(pasta, "assets", "trilha.wav")
    run([sys.executable, "-m", "sfx", os.path.join(APP, "diretor_cue.py"), "--timeline", tj, "--out", bruta], cwd=motion)
    if faixa:   # música da biblioteca por baixo dos efeitos: entra suave, termina com o vídeo
        efeitos = os.path.join(pasta, "assets", "efeitos.wav"); os.replace(bruta, efeitos)
        ff("-stream_loop", "-1", "-i", faixa, "-i", efeitos, "-filter_complex",
           f"[0:a]atrim=0:{total:.2f},asetpts=N/SR/TB,aresample=48000,loudnorm=I=-20:TP=-2,afade=t=in:d=1.2,afade=t=out:st={max(0, total - 2.5):.2f}:d=2.5[m];"
           f"[1:a]aresample=48000[e];[m][e]amix=inputs=2:normalize=0:duration=first[o]", "-map", "[o]", "-ac", "2", bruta)
        open(os.path.join(pasta, "musica.txt"), "w", encoding="utf-8").write(faixa)
    if musica_na_voz:   # a gravação já traz a música: só os efeitos, mais baixos e sem abaixar/subir
        ff("-i", bruta, "-af", "volume=-9dB", "-ar", "48000", os.path.join(pasta, "assets", "trilha-baixa.wav"))
        return
    ff("-i", os.path.join(pasta, "assets", "voz.wav"), "-i", bruta, "-filter_complex",
       f"[0:a]apad=whole_dur={total:.2f}[sc];[1:a]volume=-11dB[m];[m][sc]sidechaincompress=threshold=0.03:ratio=5:attack=40:release=500:makeup=1[o]",
       "-map", "[o]", "-ar", "48000", os.path.join(pasta, "assets", "trilha-baixa.wav"))


# ---------------------------------------------------------------- fotos de bancos grátis (domínio público / CC0)
BASE = os.path.dirname(APP)
UA = {"User-Agent": "video-studio/1.0"}


def _baixar(url, destino=None, limite=60):
    """Baixa pela internet com o curl do Windows (confere o certificado pelo sistema)."""
    r = subprocess.run(["curl", "-sfL", "--max-time", str(limite), "-A", UA["User-Agent"]] + (["-o", destino] if destino else []) + [url],
                       capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(f"download falhou ({r.returncode})")
    return r.stdout


def _openverse(q, n=3):
    import urllib.parse
    cache = os.path.join(BASE, "BANCO", "buscas")
    os.makedirs(cache, exist_ok=True)
    cj = os.path.join(cache, re.sub(r"[^a-z0-9]+", "-", q.lower())[:60] + ".json")
    if os.path.exists(cj):
        return json.load(open(cj, encoding="utf-8"))
    res = []
    palavras = q.split()
    foto = "&source=stocksnap,wordpress,nappy"   # bancos de fotografia (melhor qualidade); depois qualquer acervo
    tentativas = [(" ".join(palavras[:n]), ex) for n in range(len(palavras), max(0, len(palavras) - 2), -1) for ex in (foto + "&aspect_ratio=tall", foto)]
    tentativas += [(" ".join(palavras[:2]), "")]
    for q, extra in tentativas:
        url = "https://api.openverse.org/v1/images/?" + urllib.parse.urlencode({"q": q, "license": "cc0,pdm", "size": "large", "page_size": 12, "mature": "false"}) + extra
        try:
            d = json.loads(_baixar(url, limite=25))
        except Exception:
            return []
        res += [r for r in d.get("results", []) if r.get("url") and r.get("source") != "rawpixel" and r["url"] not in [x["url"] for x in res]]
        if len(res) >= n:
            break
    res = [{"url": r["url"], "titulo": r.get("title", ""), "fonte": r.get("source", ""), "licenca": r.get("license", ""), "pagina": r.get("foreign_landing_url", "")} for r in res[:n]]
    if res:
        json.dump(res, open(cj, "w", encoding="utf-8"), ensure_ascii=False)
    return res


def _pexels(q, fotos=4, videos=1):
    """Pexels: fotos e vídeos profissionais, grátis e livres para uso comercial (chave em app\\pexels.txt)."""
    import urllib.parse
    chave_arq = os.path.join(APP, "pexels.txt")
    if not os.path.exists(chave_arq):
        return []
    chave = open(chave_arq, encoding="utf-8").read().strip()
    cache = os.path.join(BASE, "BANCO", "buscas")
    os.makedirs(cache, exist_ok=True)
    cj = os.path.join(cache, "pexels-" + re.sub(r"[^a-z0-9]+", "-", q.lower())[:60] + ".json")
    if os.path.exists(cj):
        return json.load(open(cj, encoding="utf-8"))

    def api(url):
        r = subprocess.run(["curl", "-sfL", "--max-time", "25", "-H", "Authorization: " + chave, url], capture_output=True)
        return json.loads(r.stdout) if r.returncode == 0 and r.stdout else {}
    res = []
    termo = urllib.parse.quote(q)
    for ori in ("portrait", "landscape"):
        d = api(f"https://api.pexels.com/v1/search?query={termo}&orientation={ori}&size=large&per_page=12")
        for f in d.get("photos", []):
            if len([x for x in res if x["tipo"] == "foto"]) >= fotos:
                break
            res.append({"tipo": "foto", "url": f["src"]["original"] + "?auto=compress&cs=tinysrgb&h=2000", "titulo": f.get("alt") or q,
                        "fonte": "Pexels", "autor": f.get("photographer", ""), "licenca": "Licença Pexels (uso livre, inclusive comercial)", "pagina": f.get("url", "")})
        if len(res) >= fotos:
            break
    if videos:
        d = api(f"https://api.pexels.com/videos/search?query={termo}&orientation=portrait&size=medium&per_page=6")
        for v in d.get("videos", []):
            if v.get("duration", 0) < 5:
                continue
            arqs = [a for a in v.get("video_files", []) if a.get("file_type") == "video/mp4" and a.get("width") and a["width"] <= 1080 and a["height"] > a["width"]]
            if not arqs:
                continue
            a = max(arqs, key=lambda a: a["width"])
            res.append({"tipo": "video", "url": a["link"], "titulo": q, "fonte": "Pexels (vídeo)", "autor": (v.get("user") or {}).get("name", ""),
                        "licenca": "Licença Pexels (uso livre, inclusive comercial)", "pagina": v.get("url", "")})
            if len([x for x in res if x["tipo"] == "video"]) >= videos:
                break
    if res:
        json.dump(res, open(cj, "w", encoding="utf-8"), ensure_ascii=False)
    return res


def _pixabay(q, fotos=1, videos=1):
    """Pixabay: segunda fonte grátis e livre para uso comercial (chave em app\\pixabay.txt)."""
    import urllib.parse
    chave_arq = os.path.join(APP, "pixabay.txt")
    if not os.path.exists(chave_arq):
        return []
    chave = open(chave_arq, encoding="utf-8").read().strip()
    cache = os.path.join(BASE, "BANCO", "buscas")
    os.makedirs(cache, exist_ok=True)
    cj = os.path.join(cache, f"pixabay{fotos}{videos}-" + re.sub(r"[^a-z0-9]+", "-", q.lower())[:60] + ".json")
    if os.path.exists(cj) and time.time() - os.path.getmtime(cj) < 20 * 3600:   # links de foto do Pixabay vencem em 24 h
        return json.load(open(cj, encoding="utf-8"))

    def api(url):
        r = subprocess.run(["curl", "-sfL", "--max-time", "25", url], capture_output=True)
        return json.loads(r.stdout) if r.returncode == 0 and r.stdout else {}
    res, termo = [], urllib.parse.quote(q)
    lic = "Licença Pixabay (uso livre, inclusive comercial)"
    if fotos:
        d = api(f"https://pixabay.com/api/?key={chave}&q={termo}&image_type=photo&orientation=vertical&safesearch=true&per_page=10")
        for f in (d.get("hits") or [])[:fotos]:
            res.append({"tipo": "foto", "url": f["largeImageURL"], "titulo": f.get("tags") or q, "fonte": "Pixabay",
                        "autor": f.get("user", ""), "licenca": lic, "pagina": f.get("pageURL", "")})
    if videos:
        d = api(f"https://pixabay.com/api/videos/?key={chave}&q={termo}&safesearch=true&per_page=10")
        for v in d.get("hits") or []:
            if v.get("duration", 0) < 5:
                continue
            vs = [a for a in (v.get("videos") or {}).values() if a.get("url") and 0 < (a.get("width") or 0) <= 1920]
            if not vs:
                continue
            a = max(vs, key=lambda a: a["width"])
            res.append({"tipo": "video", "url": a["url"], "titulo": v.get("tags") or q, "fonte": "Pixabay (vídeo)",
                        "autor": v.get("user", ""), "licenca": lic, "pagina": v.get("pageURL", "")})
            if len([x for x in res if x["tipo"] == "video"]) >= videos:
                break
    if res:
        json.dump(res, open(cj, "w", encoding="utf-8"), ensure_ascii=False)
    return res


def _achar(q):
    """Junta as duas fontes: Pexels (3 fotos + 1 vídeo) + Pixabay (1 foto + 1 vídeo) = até 6 candidatas. Reserva: Openverse."""
    px = _pexels(q)
    px = [x for x in px if x["tipo"] == "foto"][:3] + [x for x in px if x["tipo"] == "video"]
    pb = _pixabay(q, fotos=1 if px else 4, videos=1)
    return (px + pb)[:6] or [dict(r, tipo="foto") for r in _openverse(q)]


ACABAMENTO = "eq=contrast=1.06:saturation=1.08:gamma=0.98,colorbalance=rm=0.03:gm=0.01:bm=-0.03"   # tom quente de cinema, igual em todas


def _folhas_busca(cand, pedidos, pasta):
    """Uma linha por busca (até 5 buscas por folha), para o Claude comparar as candidatas lado a lado."""
    from PIL import Image, ImageDraw
    W, H, cols = 230, 330, 6
    caminhos = []
    for ini in range(0, len(pedidos), 5):
        bloco = list(range(ini, min(ini + 5, len(pedidos))))
        im = Image.new("RGB", (W * cols, H * len(bloco)), "black")
        for li, j in enumerate(bloco):
            for ci, x in enumerate([x for x in cand if x["cena"] == j][:cols]):
                try:
                    a = Image.open(os.path.join(pasta, x["quadro"])).convert("RGB"); a.thumbnail((W - 6, H - 34))
                    im.paste(a, (ci * W + (W - a.width) // 2, li * H + 30))
                except Exception:
                    pass
                ImageDraw.Draw(im).text((ci * W + 6, li * H + 8), f"{x['id']} {'VIDEO' if x['tipo'] == 'video' else 'foto'}", fill="yellow")
        c = os.path.join(pasta, f"busca{ini // 5 + 1}.jpg"); im.save(c, quality=85); caminhos.append(c)
    return caminhos


def buscar_fotos(plano, pasta, midias, ff, prefixo="b"):
    """Cenas com "buscar": Pexels + Pixabay (até 6 candidatas por busca; reserva = Openverse), o Claude escolhe a mais bonita, acabamento de cor igual em todas."""
    pedidos = [c for c in plano.get("cenas") or [] if c.get("buscar")][:4 if midias else 10]
    if not pedidos:
        return midias
    cand = []
    pc = os.path.join(pasta, "assets", "busca"); os.makedirs(pc, exist_ok=True)
    for j, c in enumerate(pedidos):
        achados = _achar(str(c["buscar"]))
        for k, r in enumerate(achados):
            bruto = os.path.join(pc, f"{prefixo}{j}_{k}.bin")
            try:
                _baixar(r["url"], bruto, 90)
                if r["tipo"] == "video":
                    dest = f"assets/busca/{prefixo}{j}_{k}.mp4"
                    ff("-t", "8", "-i", bruto, "-an", "-vf", "scale=-2:1920:flags=lanczos," + ACABAMENTO, "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", os.path.join(pasta, dest))
                    quadro = f"assets/busca/{prefixo}{j}_{k}-quadro.jpg"
                    ff("-ss", "2", "-i", os.path.join(pasta, dest), "-frames:v", "1", os.path.join(pasta, quadro))
                else:
                    dest = quadro = f"assets/busca/{prefixo}{j}_{k}.jpg"
                    ff("-i", bruto, "-vf", "scale='min(1800,iw)':-2:flags=lanczos," + ACABAMENTO, "-q:v", "2", os.path.join(pasta, dest))
                cand.append({"id": f"{prefixo}{j}_{k}", "src": dest, "quadro": quadro, "tipo": r["tipo"], "nome": r["titulo"], "cena": j, "fonte": r})
            except Exception:
                pass
            finally:
                if os.path.exists(bruto):
                    os.remove(bruto)
    if not cand:
        return midias
    folhas = _folhas_busca(cand, pedidos, pasta)
    escolha = {}
    claude = shutil.which("claude") or shutil.which("claude.cmd")
    if claude:
        lista = "\n".join(f"- busca {j}: \"{c['buscar']}\" (fala: {c.get('texto') or ''}) — candidatas: {', '.join(x['id'] for x in cand if x['cena'] == j)}" for j, c in enumerate(pedidos))
        pr = (f"Veja as folhas {', '.join(folhas)} com a ferramenta Read (cada linha = uma busca). Você é diretor de arte de um anúncio de alto padrão. "
              "Para cada busca escolha a candidata com MAIS BELEZA PLÁSTICA: luz bonita (sol dourado, manhã suave), composição limpa, cores harmoniosas, sensação de sonho e aconchego — e que mostre o assunto da busca. "
              "Prefira VÍDEO quando ele for tão bonito quanto a melhor foto (dá vida ao filme). Evite repetir imagens parecidas entre buscas. "
              "REJEITE (use null) imagem com marca d'água, texto por cima, pessoa famosa/política, logotipo, cara de foto amadora, borrada ou sem graça.\n"
              f"{lista}\nResponda só JSON: {{\"0\": \"{prefixo}0_1\", \"1\": null, ...}}")
        try:
            r = subprocess.run([claude, "-p", "--model", "sonnet", "--output-format", "json", "--max-turns", "4", "--allowedTools", "Read"],
                               input=pr, capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=pasta, timeout=300)
            txt = str(json.loads(r.stdout).get("result", ""))
            escolha = json.loads(txt[txt.index("{"): txt.rindex("}") + 1])
        except Exception:
            escolha = {}
    novas, creditos = list(midias), []
    for j, c in enumerate(pedidos):
        e = escolha.get(str(j), "x") if escolha else next((x["id"] for x in cand if x["cena"] == j), None)
        x = next((x for x in cand if x["id"] == e), None)
        if x:
            novas.append({k: x[k] for k in ("id", "src", "tipo", "nome")})
            c["midia"] = x["id"]
            f = x["fonte"]
            creditos.append(f"{f['fonte']} · {f.get('autor', '')} · {f['licenca']} · {f['pagina']}")
    if creditos:
        open(os.path.join(pasta, "creditos-fotos.txt"), "w", encoding="utf-8").write("\n".join(creditos))
    return novas


def encurtar_final(plano, dur_voz, midias, inicios):
    """O encerramento (tela parada com foto/@/logo) só entra na ÚLTIMA frase: se a fala ainda continua mais de ~2 s
    depois do início dele, o vídeo parecia travado. Empurra o início para um começo de frase perto do fim e preenche com cenas."""
    fe = float(plano["final_em"])
    limite = dur_voz - 2.0
    if fe >= limite - 0.3 or not plano.get("cenas"):
        return plano
    novo = max([x for x in inicios if fe < x <= limite] or [limite])
    usadas = {}
    for c in plano["cenas"]:
        for i in [c.get("midia")] + list(c.get("midias") or []):
            if i: usadas[i] = usadas.get(i, 0) + 1
    imgs = sorted([m["id"] for m in midias if m.get("tipo") in ("foto", "video") and m["id"] != "fala"], key=lambda i: usadas.get(i, 0))
    falta = novo - fe
    if falta <= 2.5 or not imgs:
        plano["cenas"][-1]["ate"] = novo
    else:
        n = max(1, round(falta / 3.0)); passo = falta / n; ini = fe
        for k in range(n):
            plano["cenas"].append({"tipo": "foto", "de": round(ini, 3), "ate": round(ini + passo, 3), "midia": imgs[k % len(imgs)],
                                   "entrada": ["fade", "chicote", "zoom"][k % 3]})
            ini += passo
        plano["cenas"][-1]["ate"] = novo
    plano["final_em"] = round(novo, 3)
    return plano


# ---------------------------------------------------------------- músicas livres (pasta MUSICAS\<clima>)
def escolher_musica(clima, semente, fixa=None, evitar=None):
    """fixa = repetir a faixa do último vídeo; evitar = 🎲 não repetir a faixa do último vídeo."""
    import zlib
    if fixa and os.path.exists(fixa):
        return fixa
    raiz = os.path.join(BASE, "MUSICAS")
    for pasta in (clima, "calma", "alegre", "emocionante", "suspense"):
        d = os.path.join(raiz, pasta)
        fs = sorted(f for f in os.listdir(d) if f.lower().endswith((".mp3", ".wav", ".ogg", ".m4a"))) if os.path.isdir(d) else []
        if evitar and len(fs) > 1:
            fs = [f for f in fs if os.path.normcase(os.path.join(d, f)) != os.path.normcase(evitar)]
        if fs:
            return os.path.join(d, fs[zlib.crc32(semente.encode()) % len(fs)])
    return None
