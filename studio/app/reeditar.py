# ✏️ EDITAR UM VÍDEO PRONTO (modo Criativo/Diretor) a partir de um pedido em português.
# Uso: py -3 reeditar.py PROJETO CAMPANHA NOME --pedido=arquivo.txt   |   --desfazer
# O Claude olha o plano das cenas + quadros do vídeo pronto e muda SÓ o que foi pedido; depois o estúdio refaz o vídeo
# usando esse plano (a gravação, a legenda e o resto ficam iguais). Cada edição guarda o plano anterior (Desfazer).
import json, os, re, shutil, subprocess, sys, time

APP = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, APP)
BASE = os.path.dirname(APP)
import diretor   # noqa: E402


def sair(msg):
    print("ERRO: " + msg)
    sys.exit(1)


def quadros_das_cenas(pasta, plano, video):
    """Uma folha com 1 quadro do meio de cada cena, numerado (1, 2, 3…) com o tempo — para o Claude ver o vídeo atual."""
    from PIL import Image, ImageDraw
    d = os.path.join(pasta, "edicoes", "quadros"); os.makedirs(d, exist_ok=True)
    fotos = []
    for i, c in enumerate(plano["cenas"]):
        t = (float(c["de"]) + float(c["ate"])) / 2
        f = os.path.join(d, f"q{i + 1}.jpg")
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{t:.2f}", "-i", video, "-frames:v", "1",
                        "-vf", "scale=240:-2", f], check=False)
        if os.path.exists(f):
            fotos.append((i + 1, c, Image.open(f).convert("RGB")))
    if not fotos:
        return None
    col = 6; w, h = fotos[0][2].size; lin = (len(fotos) + col - 1) // col
    folha = Image.new("RGB", (col * w, lin * (h + 34)), "white")
    dr = ImageDraw.Draw(folha)
    for k, (n, c, im) in enumerate(fotos):
        x, y = (k % col) * w, (k // col) * (h + 34)
        folha.paste(im.resize((w, h)), (x, y + 34))
        dr.text((x + 6, y + 8), f"CENA {n}  {float(c['de']):.1f}-{float(c['ate']):.1f}s  {c['tipo']}", fill="black")
    out = os.path.join(pasta, "edicoes", "cenas-atuais.jpg")
    folha.save(out, quality=85)
    return out


def trocar_texto_instrucao(arq, texto):
    s = open(arq, encoding="utf-8").read() if os.path.exists(arq) else ""
    topo = re.split(r"^TEXTO:.*$", s, maxsplit=1, flags=re.M)[0].rstrip("\n")
    open(arq, "w", encoding="utf-8").write((topo + "\n" if topo else "") + "TEXTO:\n" + texto.strip() + "\n")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) < 3:
        sair("uso: reeditar.py PROJETO CAMPANHA NOME --pedido=arquivo | --desfazer")
    projeto, campanha, nome = args[:3]
    W = os.path.join(BASE, projeto, campanha)
    pasta = os.path.join(BASE, "producao", projeto, campanha, nome)
    cache = os.path.join(pasta, "plano.json")
    pronto = os.path.join(W, "PRONTOS", nome + ".mp4")
    if not os.path.exists(cache) or not os.path.exists(os.path.join(pasta, "props.json")):
        sair("este vídeo foi feito no modo Rápido (ou ainda não foi produzido). A edição por pedido só funciona em vídeos do modo Criativo. Use ✎ Abrir para editar.")
    plano = json.load(open(cache, encoding="utf-8"))
    props = json.load(open(os.path.join(pasta, "props.json"), encoding="utf-8"))
    dur_voz = float(props["durVoz"])
    hist = os.path.join(pasta, "edicoes"); os.makedirs(hist, exist_ok=True)
    diario = os.path.join(hist, "historico.txt")
    agora = time.strftime("%d/%m %H:%M")

    if "--desfazer" in sys.argv:
        antigos = sorted(f for f in os.listdir(hist) if f.startswith("plano-") and f.endswith(".json"))
        if not antigos:
            sair("não há edição para desfazer neste vídeo.")
        ult = os.path.join(hist, antigos[-1])
        shutil.copy(ult, cache); os.remove(ult)
        resumo = "Desfiz a última edição: o vídeo volta a ficar como estava antes dela."
        pedido = "(desfazer)"
    else:
        arq = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--pedido=")), "")
        pedido = open(arq, encoding="utf-8").read().strip() if arq and os.path.exists(arq) else ""
        if not pedido:
            sair("escreva o que você quer mudar no vídeo.")
        claude = shutil.which("claude") or shutil.which("claude.cmd")
        if not claude:
            sair("não achei o Claude neste computador.")
        midias = plano.get("midias") or []
        atual = {k: plano.get(k) for k in ("clima", "musica", "final_em", "final_texto", "letra", "paleta", "sons")}
        atual["cenas"] = [{k: v for k, v in c.items() if k != "buscar"} for c in plano["cenas"]]
        falas = "\n".join(f"[{g['st']:.2f}–{g['en']:.2f}] {' '.join(w['text'] for w in g['words'])}" for g in props.get("grupos") or [])
        lista_m = "\n".join(f"- {m['id']} ({m.get('tipo')}): {m.get('nome', '')}" for m in midias)
        folha = quadros_das_cenas(pasta, plano, pronto) if os.path.exists(pronto) else None
        extras = [f for f in (folha, os.path.join(pasta, "midias.jpg")) if f and os.path.exists(f)]
        musica_atual = open(os.path.join(pasta, "musica.txt"), encoding="utf-8").read().strip() if os.path.exists(os.path.join(pasta, "musica.txt")) else "nenhuma (a gravação já tem música)"
        prompt = f"""Você é o editor de um vídeo vertical curto JÁ PRONTO. O autor (pessoa leiga) pediu uma mudança. Faça SÓ o que ele pediu; todo o resto fica IGUAL.

PEDIDO DO AUTOR: {pedido}

{"Veja com a ferramenta Read: " + " e ".join(extras) + " (a 1ª mostra 1 quadro de cada cena do vídeo atual, numeradas CENA 1, 2, 3… na ordem; a outra, se houver, mostra as fotos do autor)." if extras else ""}

FALA GRAVADA (tempos em segundos; a fala dura {dur_voz:.2f} s e NÃO pode mudar):
{falas}

MÍDIAS JÁ DISPONÍVEIS (ids):
{lista_m}

MÚSICA ATUAL: {os.path.basename(musica_atual)} (clima "{plano.get('musica')}")

PLANO ATUAL (JSON):
{json.dumps(atual, ensure_ascii=False)}

TIPOS DE CENA PERMITIDOS:
{diretor.CATALOGO}

LETRA (visual dos textos, campo "letra"): par {diretor.LETRAS['par']}, caixa {diretor.LETRAS['caixa']}, legenda {diretor.LETRAS['legenda']}, tam {diretor.LETRAS['tam']}, cor = cor de destaque em hex.

COMO EDITAR:
- "Cena N" = a N-ésima cena do plano (a mesma numeração da folha). O autor também pode citar o segundo ("no segundo 12") ou o que aparece ("a foto do ônibus").
- Trocar uma imagem: use outro id da lista OU ponha "buscar": "busca em INGLÊS (2-4 palavras)" nessa cena para o estúdio procurar uma foto/vídeo novo e bonito.
- Mudar texto na tela, emoji, tipo de cena, entrada, luz, tempos das cenas (sempre nos fins de frase), final_texto, clima, letra: edite os campos.
- Trocar a música: mude "musica" (calma, alegre, emocionante, suspense) e/ou ponha "trocar_faixa": true (outra faixa); se o autor citar uma música pelo nome, ponha o nome em "faixa". Músicas da biblioteca: {", ".join(os.path.relpath(f, os.path.join(BASE, "MUSICAS")) for f in diretor.faixas())}
- Cores do vídeo (tarjas, vistos, destaques): "paleta" = uma destas: {", ".join(diretor.PALETAS)}.
- Efeitos sonoros: "sons" = um destes conjuntos: {", ".join(diretor.KITS_SOM)} (cristal = agudo e delicado; grave = forte; suave = baixinho; vento = whooshes longos; madeira = cliques secos).
- Palavra errada na LEGENDA (o texto falado escrito embaixo): devolva em "legenda" a fala INTEIRA corrigida (só a correção; nunca reescreva o que foi falado). Senão "".
- Fora do alcance (mudar o que foi falado, volume da voz, cortar trechos da fala, aumentar o vídeo): não mude nada disso e explique em "nao_deu" em 1 frase simples.

Responda SÓ com o JSON:
{{"plano": {{"clima": "...", "musica": "...", "final_em": 0.0, "final_texto": "...", "letra": {{...}}, "cenas": [...]}}, "trocar_faixa": false, "faixa": "", "legenda": "", "resumo": "o que mudei, em 1 ou 2 frases simples, sem termos técnicos", "nao_deu": ""}}"""
        try:
            r = subprocess.run([claude, "-p", "--model", "sonnet", "--output-format", "json", "--max-turns", "4", "--allowedTools", "Read"],
                               input=prompt, capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=pasta, timeout=300)
            txt = str(json.loads(r.stdout).get("result", ""))
            resp = json.loads(txt[txt.index("{"): txt.rindex("}") + 1])
        except Exception as e:
            sair(f"o Claude não conseguiu entender o pedido agora ({str(e)[:120]}). Tente de novo com outras palavras.")
        json.dump({"pedido": pedido, "resposta": resp}, open(os.path.join(hist, "ultima-resposta.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        novo = resp.get("plano") or {}
        if not novo.get("cenas"):
            sair((resp.get("nao_deu") or "não consegui montar a edição.") + " Nada foi mudado.")
        # guarda o plano de antes (para ✖ Desfazer)
        shutil.copy(cache, os.path.join(hist, time.strftime("plano-%Y%m%d-%H%M%S.json")))
        sys.path.insert(0, APP)
        import estudio
        n = len([f for f in os.listdir(hist) if f.startswith("plano-")])
        creditos_antes = open(os.path.join(pasta, "creditos-fotos.txt"), encoding="utf-8").read() if os.path.exists(os.path.join(pasta, "creditos-fotos.txt")) else ""
        midias = diretor.buscar_fotos(novo, pasta, midias, estudio.ff, prefixo=f"e{n}_")
        if creditos_antes:
            novos = open(os.path.join(pasta, "creditos-fotos.txt"), encoding="utf-8").read() if os.path.exists(os.path.join(pasta, "creditos-fotos.txt")) else ""
            if novos != creditos_antes:
                open(os.path.join(pasta, "creditos-fotos.txt"), "w", encoding="utf-8").write(creditos_antes.rstrip() + ("\n" + novos if novos else ""))
        v = diretor.validar(novo, dur_voz, midias, bool(props.get("fala")))
        for k in ("marca", "variar", "_faixa_fixa", "_faixa_evitar"):
            if k in plano:
                v[k] = plano[k]
        letra = dict(plano.get("letra") or {})
        for k, val in (novo.get("letra") or {}).items():
            if (k in diretor.LETRAS and val in diretor.LETRAS[k]) or (k == "cor" and re.fullmatch(r"#[0-9a-fA-F]{6}", str(val))):
                letra[k] = val
        v["letra"] = letra or plano.get("letra")
        v["paleta"], v["sons"], v["faixa"] = plano.get("paleta"), plano.get("sons"), plano.get("faixa")
        if novo.get("paleta") in diretor.PALETAS:
            v["paleta"] = novo["paleta"]; letra["cor"] = diretor.PALETAS[novo["paleta"]]
        if novo.get("sons") in diretor.KITS_SOM:
            v["sons"] = novo["sons"]
        if resp.get("trocar_faixa") or v.get("musica") != plano.get("musica"):
            rec = diretor.ler_receita(os.path.join(BASE, projeto))
            v["faixa"] = diretor.escolher_faixa(v.get("musica", "calma"), rec, True, str(resp.get("faixa") or ""), True, [musica_atual])
        v["midias"] = midias
        v["origem"] = "editado"
        plano = v
        legenda = str(resp.get("legenda") or "").strip()
        if len(legenda.split()) >= 5:
            trocar_texto_instrucao(os.path.join(W, "INSTRUÇÃO", nome + ".txt"), legenda)
        resumo = (resp.get("resumo") or "Fiz a mudança pedida.") + (" Não deu para: " + resp["nao_deu"] if resp.get("nao_deu") else "")

    plano["editado"] = True
    plano["dur_voz"] = round(dur_voz, 3)
    json.dump(plano, open(cache, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(diario, "a", encoding="utf-8").write(f"{agora} | pedido: {pedido} | feito: {resumo}\n")
    open(os.path.join(hist, "ultima-edicao.txt"), "w", encoding="utf-8").write(resumo)
    print(f"[{nome}] EDIÇÃO: {resumo}", flush=True)

    # refaz o vídeo com o plano editado (o antigo fica guardado em PRONTOS como "(antigo …)", igual ao ↻ Refazer)
    if os.path.exists(pronto):
        os.replace(pronto, pronto.replace(".mp4", f" (antigo {int(time.time() * 1000)}).mp4"))
    r = subprocess.run([sys.executable, os.path.join(APP, "estudio.py"), projeto, nome, "--campanha=" + campanha], cwd=APP)
    sys.exit(r.returncode)


if __name__ == "__main__":
    main()
