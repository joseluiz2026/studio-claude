# -*- coding: utf-8 -*-
"""📋 Descrição da postagem: cria "<vídeo> - descrição.txt" em PRONTOS (Instagram, TikTok, WhatsApp/Shorts + hashtags).
Usa o Claude do autor (claude -p), sem custo extra. Só usa fatos do texto do vídeo e da instrução — nunca inventa preço ou número.
Uso: py -3 legenda.py <pasta do projeto> <pasta da campanha> <nome do vídeo> [--forcar]"""
import json, os, re, shutil, subprocess, sys

EXEMPLO = """====================================================
📸 INSTAGRAM (Reels / Feed)
====================================================
<gancho de 1 linha com 1-2 emojis>

<2-3 linhas apresentando o assunto>

<lista curta com emoji no início de cada linha, só com fatos do texto>

<1 linha emocional>

👉 <chamada para ação: direct / WhatsApp>

<Nome · profissão · informação importante (selo)>

#Hashtag1 #Hashtag2 #Hashtag3 #Hashtag4 #Hashtag5

====================================================
🎵 TIKTOK
====================================================
<1 parágrafo curto, até 220 caracteres, com o principal + chamada + informação importante (selo)>

#Hashtag1 #Hashtag2 #Hashtag3 #Hashtag4

====================================================
💬 WHATSAPP STATUS / ▶️ YOUTUBE SHORTS
====================================================
Título: <até 70 caracteres>
Texto: <1 linha + informação importante (selo)>"""


def ler_instrucao(path):
    campos, livre, texto = {}, [], False
    if not os.path.exists(path):
        return campos, ""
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
    return campos, "\n".join(livre).strip()


def ler(p):
    try:
        return open(p, encoding="utf-8", errors="replace").read().strip()
    except Exception:
        return ""


def gerar(P, W, nome, forcar=False):
    destino = os.path.join(W, "PRONTOS", nome + " - descrição.txt")
    if os.path.exists(destino) and not forcar:
        return destino
    campos, texto = ler_instrucao(os.path.join(W, "INSTRUÇÃO", nome + ".txt"))
    if not texto:
        return None
    try:
        cfg = json.load(open(os.path.join(P, "config.json"), encoding="utf-8"))
    except Exception:
        cfg = {}
    claude = shutil.which("claude") or shutil.which("claude.cmd")
    if not claude:
        return None
    info = {k: campos[k] for k in ("TEMA", "OBJETIVO", "CARTÕES", "CARTOES") if campos.get(k)}
    dados = {k: cfg[k] for k in ("nome", "cargo", "selo", "cta_rotulo", "cta_valor", "hashtag") if cfg.get(k)}
    pr = f"""Escreva as descrições de postagem (o texto que vai abaixo do vídeo) do vídeo abaixo, em português do Brasil, no MESMO FORMATO do modelo.

QUEM POSTA (perfil): {ler(os.path.join(P, "perfil.txt"))}
DADOS DO PERFIL: {json.dumps(dados, ensure_ascii=False)}
CAMPANHA: {ler(os.path.join(W, "campanha.txt"))}
INFORMAÇÕES DO VÍDEO: {json.dumps(info, ensure_ascii=False)}
TEXTO FALADO NO VÍDEO: {texto}

REGRAS:
1. Use SÓ fatos que estão no texto falado, nas informações ou na campanha. NUNCA invente preço, metragem, endereço, número, telefone ou benefício. Se houver diferença entre campanha e texto falado, siga o texto falado.
2. Se houver "selo" nos dados (informação importante do autor: CRECI, CNPJ, registro profissional, endereço, aviso legal…), copie-o EXATAMENTE como está em TODAS as versões (pode ser exigência legal, ex.: CRECI na publicidade de imóveis). Sem selo, não invente nenhum.
3. Hashtags: de 3 a 5, relevantes (nada de 30 hashtags): 1 da cidade/região citada (ex. #SaoPauloSP, só se uma cidade for citada), 1-2 do assunto (ex. #ReceitaFit), 1 de estilo de vida e 1 da marca do autor (use exatamente "hashtag" dos dados, se houver; senão crie a partir do nome/perfil). Sem acento nas hashtags.
4. Português correto, tom humano e acolhedor, sem exagero de vendedor. Corrija erros de digitação dos dados (ex. "Espírito Santos" → "Espírito Santo").
5. Se houver telefone/WhatsApp nos dados, use na chamada; se não houver, diga "me chama no direct ou no WhatsApp".
6. Responda SÓ com o texto final das descrições, começando pela primeira linha de "=====". Nada antes nem depois.

MODELO:
{EXEMPLO}"""
    try:
        r = subprocess.run([claude, "-p", "--model", "sonnet", "--output-format", "json", "--max-turns", "1"],
                           input=pr, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
        txt = str(json.loads(r.stdout).get("result", "")).strip()
    except Exception as e:
        print(f"[{nome}] aviso: não consegui criar a descrição ({e})")
        return None
    if "INSTAGRAM" not in txt:
        print(f"[{nome}] aviso: a descrição veio estranha, não salvei")
        return None
    txt = txt[txt.index("="):] if "=" in txt else txt
    cab = f"DESCRIÇÃO DA POSTAGEM — {nome}\n(confira antes de postar: números, preços e dados vêm só do texto do vídeo)\n\n"
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    open(destino, "w", encoding="utf-8").write(cab + txt + "\n")
    return destino


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    d = gerar(a[0], a[1], a[2], "--forcar" in sys.argv)
    print("OK " + d if d else "ERRO")
