"""Estilos do Estúdio: cada um é uma "receita" (fonte, legenda, cortes, movimento, transição, cartões, fundo).
As cores vêm sempre da marca do projeto (config.json). Escolha: campo ESTILO da instrução > "estilo" do config > classico.
"""
import os

ESTILOS = {
    "classico": dict(nome="Clássico", fonte="Montserrat", peso=800, tam=66, maius=False, leg="karaoke",
                     corte=(2.2, 3.5), zoom=1.09, trans="fade", tdur=0.2, pb=False, colagem=False,
                     cartao="branco", fundo="bolhas", sombra=0.55, vinheta=False),
    "impacto": dict(nome="Impacto", fonte="Archivo Black", peso=400, tam=82, maius=True, leg="pop",
                    corte=(1.5, 2.2), zoom=1.15, trans="flash", tdur=0.12, pb=False, colagem=False,
                    cartao="destaque", fundo="bolhas-rapidas", sombra=0.6, vinheta=False),
    "elegante": dict(nome="Elegante", fonte="Playfair Display", peso=700, tam=64, maius=False, leg="revela",
                     corte=(3.6, 4.6), zoom=1.05, trans="fade", tdur=0.7, pb=False, colagem=False,
                     cartao="fino", fundo="seda", sombra=0.5, vinheta=True),
    "explicativo": dict(nome="Explicativo", fonte="Poppins", peso=700, tam=60, maius=False, leg="caixa",
                        corte=(2.8, 3.6), zoom=1.06, trans="deslize", tdur=0.35, pb=False, colagem=False,
                        cartao="numerado", fundo="grade", sombra=0.35, vinheta=False),
    "minimalista": dict(nome="Minimalista P&B", fonte="Inter", peso=700, tam=58, maius=False, leg="suave",
                        corte=(2.8, 3.8), zoom=1.03, trans="corte", tdur=0.0, pb=True, colagem=False,
                        cartao="linha", fundo="preto", sombra=0.65, vinheta=True),
    "colagem": dict(nome="Colagem", fonte="Oswald", peso=700, tam=70, maius=True, leg="marcador",
                    corte=(2.2, 3.0), zoom=1.0, trans="deslize", tdur=0.4, pb=False, colagem=True,
                    cartao="post-it", fundo="papel", sombra=0.0, vinheta=False),
}


def escolher(campos, cfg):
    e = (campos.get("ESTILO") or cfg.get("estilo") or "classico").strip().lower()
    e = {"clássico": "classico", "minimalista p&b": "minimalista"}.get(e, e)
    return e if e in ESTILOS else "classico"


def esc(s):
    return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def scene(cid, css, corpo, js):
    return (f'<template>\n<style>\n#root{{position:absolute;inset:0;overflow:hidden}}\n{css}\n</style>\n'
            f'<div id="root" data-composition-id="{cid}" data-width="1080" data-height="1920">\n{corpo}\n</div>\n'
            f'<script>\nconst tl = gsap.timeline({{ paused: true }});\n{js}\nwindow.__timelines["{cid}"] = tl;\n</script>\n</template>\n')


# ---------------------------------------------------------------- fotos e cortes
def preparar_fotos(fotos, pasta, E, ff, dims):
    saida = []
    img = os.path.join(pasta, "assets", "img")
    os.makedirs(img, exist_ok=True)
    cinza = ",format=gray" if E["pb"] else ""
    for i, f in enumerate(fotos):
        w, h = dims(f)
        nome = f"f{i}"
        if not E["colagem"] and h / w >= 1.3 and h >= 1300:
            ff("-i", f, "-vf", f"scale=1242:2208:force_original_aspect_ratio=increase,crop=1242:2208{cinza}", "-q:v", "3", os.path.join(img, nome + ".jpg"))
            saida.append({"modo": "cheia", "src": f"assets/img/{nome}.jpg"})
        elif not E["colagem"] and w / h >= 1.2 and h >= 1300:
            ff("-i", f, "-vf", f"crop=ih*9/16:ih,scale=1242:2208{cinza}", "-q:v", "3", os.path.join(img, nome + ".jpg"))
            saida.append({"modo": "cheia", "src": f"assets/img/{nome}.jpg"})
        else:
            if not E["colagem"]:
                ff("-i", f, "-vf", f"scale=1242:2208:force_original_aspect_ratio=increase,crop=1242:2208,gblur=sigma=40,eq=brightness=-0.08{cinza}", "-q:v", "4", os.path.join(img, nome + "-fundo.jpg"))
            ff("-i", f, "-vf", f"scale='min(1200,iw)':-2{cinza}", "-q:v", "3", os.path.join(img, nome + ".jpg"))
            cw, ch = dims(os.path.join(img, nome + ".jpg"))
            larg = 860 if E["colagem"] else 940
            alt = min(int(larg * ch / cw), 700 if E["colagem"] else 760)
            saida.append({"modo": "cartao", "src": f"assets/img/{nome}.jpg", "fundo": f"assets/img/{nome}-fundo.jpg", "alt": alt, "larg": larg})
    return saida


def cortes(grupos, dur, n_fotos, E):
    lo, hi = E["corte"]
    alvo = min(hi, max(lo, dur / max(1, n_fotos))) if n_fotos else 2.6
    t, lista = 0.0, [0.0]
    for g in grupos:
        s = g[0]["start"]
        if s - t >= alvo and dur - s >= 1.2:
            lista.append(s - 0.1); t = s
    return lista


# ---------------------------------------------------------------- fundo (fotos, vídeo ou fundo animado)
def _fundo_animado(E, cfg, dur):
    m, e, d = cfg["cor_marca"], cfg["cor_escura"], cfg["cor_destaque"]
    corpo, js, css = [], [], ""
    f = E["fundo"]
    if f.startswith("bolhas"):
        rap = 0.45 if f == "bolhas-rapidas" else 1.0
        css = f"#root{{background:radial-gradient(120% 80% at 50% 30%, {m} 0%, {e} 65%)}}.bola{{position:absolute;border-radius:50%;opacity:.35}}"
        for i, (x, y, s, c) in enumerate([(-200, 200, 700, m), (600, 900, 800, d), (100, 1400, 600, "#ffffff")]):
            corpo.append(f'<div id="b{i}" class="clip bola" data-start="0" data-duration="{dur:.2f}" style="left:{x}px;top:{y}px;width:{s}px;height:{s}px;z-index:1"><div id="b{i}-i" style="width:100%;height:100%;border-radius:50%;background:radial-gradient(circle,{c} 0%,transparent 70%)"></div></div>')
            js.append(f'tl.fromTo("#b{i}-i",{{x:0,y:0,scale:1}},{{x:{[160,-180,120][i]},y:{[200,-160,-220][i]},scale:{[1.3,0.85,1.2][i]},duration:{dur*rap:.2f},ease:"sine.inOut",yoyo:true,repeat:{int(1/rap)}}},0);')
    elif f == "seda":
        css = (f"#root{{background:linear-gradient(160deg,{e} 0%,#000 100%)}}"
               f".fio{{position:absolute;left:-200px;width:1480px;height:2px;background:linear-gradient(90deg,transparent,{d},transparent);opacity:.5}}")
        for i, y in enumerate((520, 980, 1440)):
            corpo.append(f'<div id="s{i}" class="clip" data-start="0" data-duration="{dur:.2f}" style="position:absolute;inset:0;z-index:1"><div id="s{i}-i" class="fio" style="top:{y}px"></div></div>')
            js.append(f'tl.fromTo("#s{i}-i",{{x:-300,opacity:0}},{{x:300,opacity:.55,duration:{dur:.2f},ease:"sine.inOut"}},0);')
    elif f == "grade":
        css = (f"#root{{background:{e}}}"
               f"#gr-i{{position:absolute;left:-120px;top:-120px;width:1320px;height:2160px;"
               f"background-image:linear-gradient(rgba(255,255,255,.07) 2px,transparent 2px),linear-gradient(90deg,rgba(255,255,255,.07) 2px,transparent 2px);background-size:90px 90px}}"
               f"#gr-b{{position:absolute;left:640px;top:240px;width:520px;height:520px;border-radius:50%;background:radial-gradient(circle,{m} 0%,transparent 70%);opacity:.6}}")
        corpo.append(f'<div id="gr" class="clip" data-start="0" data-duration="{dur:.2f}" style="position:absolute;inset:0;z-index:1"><div id="gr-i"></div><div id="gr-b"></div></div>')
        js.append(f'tl.fromTo("#gr-i",{{x:0,y:0}},{{x:90,y:90,duration:{dur:.2f},ease:"none"}},0);')
        js.append(f'tl.fromTo("#gr-b",{{x:0,y:0,scale:1}},{{x:-420,y:900,scale:1.4,duration:{dur:.2f},ease:"sine.inOut"}},0);')
    elif f == "preto":
        css = "#root{background:#050505}#an-i{position:absolute;left:290px;top:560px;width:500px;height:500px;border-radius:50%;border:2px solid rgba(255,255,255,.35)}"
        corpo.append(f'<div id="an" class="clip" data-start="0" data-duration="{dur:.2f}" style="position:absolute;inset:0;z-index:1"><div id="an-i"></div></div>')
        js.append(f'tl.fromTo("#an-i",{{scale:.8,opacity:.2}},{{scale:1.25,opacity:.6,duration:{dur:.2f},ease:"sine.inOut"}},0);')
    elif f == "papel":
        css = ("#root{background:#efe6d4;background-image:radial-gradient(rgba(0,0,0,.05) 1px,transparent 1px);background-size:7px 7px}"
               ".rec{position:absolute;opacity:.9;box-shadow:0 8px 20px rgba(0,0,0,.12)}")
        for i, (x, y, w, h, c, r) in enumerate([(-80, 140, 520, 340, m, -6), (620, 620, 520, 420, d, 5), (40, 1380, 640, 380, e, -3)]):
            corpo.append(f'<div id="r{i}" class="clip" data-start="0" data-duration="{dur:.2f}" style="position:absolute;inset:0;z-index:1"><div id="r{i}-i" class="rec" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;background:{c}"></div></div>')
            js.append(f'tl.fromTo("#r{i}-i",{{rotation:{r},y:0}},{{rotation:{-r/2:.1f},y:{[-40,50,-30][i]},duration:{dur:.2f},ease:"sine.inOut"}},0);')
    return css, corpo, js


def html_fundo(fotos, video, cuts, dur, cfg, E):
    css = (".tom{position:absolute;inset:0;overflow:hidden}"
           ".tom img.cheia{position:absolute;left:-81px;top:-144px;width:1242px;height:2208px;object-fit:cover}"
           f".tom .sombra{{position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,.25) 0%,rgba(0,0,0,0) 28%,rgba(0,0,0,0) 45%,rgba(0,0,0,{E['sombra']}) 75%,rgba(0,0,0,.3) 100%)}}"
           ".cartao{position:absolute;border-radius:28px;overflow:hidden;box-shadow:0 30px 80px rgba(0,0,0,.45);border:6px solid rgba(255,255,255,.92)}"
           ".cartao img{display:block;width:100%;height:100%;object-fit:cover}"
           ".polar{position:absolute;background:#fff;padding:22px 22px 70px;box-shadow:0 22px 50px rgba(0,0,0,.28)}"
           ".polar img{display:block;width:100%;height:100%;object-fit:cover}"
           ".fita{position:absolute;width:180px;height:46px;background:rgba(255,236,150,.85);top:-22px;left:50%;margin-left:-90px;transform:rotate(-4deg)}"
           "#vid{position:absolute;left:0;top:0;width:1080px;height:1920px;object-fit:cover}"
           "#flash-i{position:absolute;inset:0;background:#fff;opacity:0}"
           "#vinh{position:absolute;inset:0;background:radial-gradient(ellipse at center,transparent 50%,rgba(0,0,0,.55) 100%)}")
    corpo, js = [], []
    fcss, fcorpo, fjs = _fundo_animado(E, cfg, dur)
    if video:
        corpo.append(f'<video id="vid" class="clip" src="{video}" muted playsinline data-start="0" data-duration="{dur:.2f}" style="z-index:1"></video>')
        corpo.append('<div id="vsombra" class="clip tom" data-start="0" data-duration="%.2f" style="z-index:2"><div class="sombra"></div></div>' % dur)
    elif fotos:
        if E["colagem"]:
            css += fcss; corpo += fcorpo; js += fjs
        for i, t in enumerate(cuts):
            fim = cuts[i + 1] + (E["tdur"] if E["trans"] == "fade" else 0.2) if i + 1 < len(cuts) else dur
            d = fim - t
            f = fotos[i % len(fotos)]
            z = i + 10
            if E["colagem"]:
                larg, alt = f["larg"], f["alt"]
                left, top = 110 + (i % 2) * 20, 290 + max(0, (700 - alt) // 2)
                rot = [-4, 3.5, -2.5, 4.5][i % 4]
                corpo.append(f'<div id="t{i}" class="clip" data-start="{t:.2f}" data-duration="{d:.2f}" style="position:absolute;inset:0;z-index:{z}">'
                             f'<div id="t{i}-c" class="polar" style="left:{left}px;top:{top}px;width:{larg}px;height:{alt + 92}px"><img src="{f["src"]}" alt="" /><div class="fita"></div></div></div>')
                js.append(f'tl.fromTo("#t{i}-c",{{x:{900 if i % 2 else -900},rotation:{rot * 3}}},{{x:0,rotation:{rot},duration:{E["tdur"]:.2f},ease:"power3.out"}},{t:.2f});')
                js.append(f'tl.fromTo("#t{i}-c",{{scale:1}},{{scale:1.04,duration:{max(0.1, d - E["tdur"]):.2f},ease:"none",immediateRender:false}},{t + E["tdur"]:.2f});')
                continue
            if f["modo"] == "cheia":
                corpo.append(f'<div id="t{i}" class="clip tom" data-start="{t:.2f}" data-duration="{d:.2f}" style="z-index:{z}"><img id="t{i}-i" class="cheia" src="{f["src"]}" alt="" /><div class="sombra"></div></div>')
                alvo = f"#t{i}-i"
                if E["trans"] == "flash" and i:   # soco de zoom no corte
                    js.append(f'tl.fromTo("{alvo}",{{scale:{E["zoom"] + 0.08:.2f}}},{{scale:1,duration:.35,ease:"power3.out"}},{t:.2f});')
                    js.append(f'tl.fromTo("{alvo}",{{scale:1}},{{scale:{E["zoom"]:.2f},duration:{max(0.1, d - 0.35):.2f},ease:"none",immediateRender:false}},{t + 0.35:.2f});')
                else:
                    js.append(f'tl.fromTo("{alvo}",{{scale:1,xPercent:{-1.5 if i % 2 else 1.5}}},{{scale:{E["zoom"]:.2f},xPercent:0,duration:{d:.2f},ease:"none"}},{t:.2f});')
            else:
                top = 300 + max(0, (640 - f["alt"]) // 2)
                corpo.append(f'<div id="t{i}" class="clip tom" data-start="{t:.2f}" data-duration="{d:.2f}" style="z-index:{z}"><img id="t{i}-f" class="cheia" src="{f["fundo"]}" alt="" /><div id="t{i}-c" class="cartao" style="left:70px;width:940px;top:{top}px;height:{f["alt"]}px"><img src="{f["src"]}" alt="" /></div></div>')
                js.append(f'tl.fromTo("#t{i}-c",{{y:70,scale:.94}},{{y:0,scale:1,duration:.55,ease:"power3.out"}},{t+0.05:.2f});')
                js.append(f'tl.fromTo("#t{i}-f",{{scale:1.05}},{{scale:{E["zoom"] + 0.03:.2f},duration:{d:.2f},ease:"none"}},{t:.2f});')
            if i:
                if E["trans"] == "fade":
                    js.append(f'tl.fromTo("#t{i}",{{opacity:0}},{{opacity:1,duration:{E["tdur"]:.2f},ease:"power1.out"}},{t:.2f});')
                elif E["trans"] == "deslize":
                    js.append(f'tl.fromTo("#t{i}",{{xPercent:100}},{{xPercent:0,duration:{E["tdur"]:.2f},ease:"power3.out"}},{t:.2f});')
        if E["trans"] == "flash" and len(cuts) > 1:
            corpo.append(f'<div id="flash" class="clip" data-start="0" data-duration="{dur:.2f}" style="position:absolute;inset:0;z-index:500"><div id="flash-i"></div></div>')
            for t in cuts[1:]:
                js.append(f'tl.fromTo("#flash-i",{{opacity:.75}},{{opacity:0,duration:.18,ease:"power2.out",immediateRender:false}},{t:.2f});')
    else:
        css += fcss; corpo += fcorpo; js += fjs
    if E["vinheta"]:
        corpo.append(f'<div id="vinh" class="clip" data-start="0" data-duration="{dur:.2f}" style="z-index:600"></div>')
    return scene("fundo", css, "\n".join(corpo), "\n".join(js))


# ---------------------------------------------------------------- legendas
def html_legendas(grupos, cfg, fim, E):
    d, m, e = cfg["cor_destaque"], cfg["cor_marca"], cfg["cor_escura"]
    fonte = f'font-family:"{E["fonte"]}",sans-serif;font-weight:{E["peso"]};font-size:{E["tam"]}px;line-height:1.14;' + ("text-transform:uppercase;" if E["maius"] else "")
    sombra = "text-shadow:0 4px 18px rgba(0,0,0,.75),0 2px 4px rgba(0,0,0,.6);"
    estilo_linha = {
        "karaoke": f"color:#fff;{sombra}",
        "pop": f"color:#fff;{sombra}",
        "revela": f"color:#fff;{sombra}",
        "suave": "color:#fff;text-shadow:0 2px 10px rgba(0,0,0,.8);",
        "caixa": f"color:{e};background:#fff;padding:14px 26px 18px;border-radius:22px;box-shadow:0 14px 40px rgba(0,0,0,.35);",
        "marcador": f"color:#111;background:{d};padding:8px 26px 12px;box-shadow:6px 8px 0 rgba(0,0,0,.85);",
    }[E["leg"]]
    css = ('.grupo{position:absolute;left:0;width:1080px;top:1010px;height:230px;display:flex;align-items:flex-end;justify-content:center;overflow:visible}'
           f'.linha{{max-width:880px;text-align:center;{fonte}{estilo_linha}}}'
           '.linha span{display:inline-block}'
           + (f'.linha span.w{{border-radius:12px;padding:0 6px}}' if E["leg"] == "caixa" else ''))
    corpo, js = [], []
    for g, ws in enumerate(grupos):
        st = max(0.1, ws[0]["start"] - 0.08)
        en = ws[-1]["end"] + 0.12
        nxt = grupos[g + 1][0]["start"] - 0.08 if g + 1 < len(grupos) else fim
        if nxt - en < 0.5:
            en = nxt
        en = min(en, fim)
        spans = " ".join(f'<span id="p{g}-{k}" class="w">{esc(w["text"])}</span>' for k, w in enumerate(ws))
        corpo.append(f'<div id="g{g}" class="clip grupo" data-start="{st:.2f}" data-duration="{en-st:.2f}"><div id="g{g}-l" class="linha">{spans}</div></div>')
        if E["leg"] == "marcador":
            js.append(f'tl.fromTo("#g{g}-l",{{opacity:0,rotation:-5,scale:.85}},{{opacity:1,rotation:{-1.5 if g % 2 else 1.2},scale:1,duration:.22,ease:"back.out(2)"}},{st:.2f});')
        else:
            js.append(f'tl.fromTo("#g{g}-l",{{opacity:0,y:18}},{{opacity:1,y:0,duration:.18,ease:"power2.out"}},{st:.2f});')
        for k, w in enumerate(ws):
            s = f"#p{g}-{k}"
            if E["leg"] == "karaoke":
                js.append(f'tl.fromTo("{s}",{{color:"#ffffff"}},{{color:"{d}",duration:.08}},{w["start"]:.2f});')
            elif E["leg"] == "pop":
                js.append(f'tl.fromTo("{s}",{{color:"#ffffff",scale:1}},{{color:"{d}",scale:1.18,duration:.1,ease:"power2.out"}},{w["start"]:.2f});')
                js.append(f'tl.to("{s}",{{scale:1,duration:.14,ease:"power2.in"}},{w["start"] + 0.1:.2f});')
            elif E["leg"] in ("revela", "suave"):
                t0 = max(st, w["start"] - 0.05)
                js.append(f'tl.fromTo("{s}",{{opacity:.18}},{{opacity:1,duration:{max(0.04, min(0.25 if E["leg"] == "revela" else 0.15, en - 0.13 - t0)):.2f},ease:"power1.out"}},{t0:.2f});')
            elif E["leg"] == "caixa":
                js.append(f'tl.fromTo("{s}",{{backgroundColor:"rgba(0,0,0,0)",color:"{e}"}},{{backgroundColor:"{m}",color:"#ffffff",duration:.08}},{w["start"]:.2f});')
                js.append(f'tl.to("{s}",{{backgroundColor:"rgba(0,0,0,0)",color:"{e}",duration:.1}},{max(w["start"] + 0.1, w["end"]):.2f});')
        js.append(f'tl.to("#g{g}-l",{{opacity:0,duration:.12,ease:"power2.in"}},{en-0.12:.2f});')
        js.append(f'tl.set("#g{g}-l",{{opacity:0}},{en:.2f});')
    return scene("legendas", css, "\n".join(corpo), "\n".join(js))


# ---------------------------------------------------------------- cartões de destaque
def html_cartoes(cartoes, cfg, E):
    d, m, e = cfg["cor_destaque"], cfg["cor_marca"], cfg["cor_escura"]
    f = f'font-family:"{E["fonte"]}",sans-serif;'
    base = '.cartao-t{position:absolute;left:0;width:1080px;top:330px;display:flex;justify-content:center}'
    estilos = {
        "branco": (f'.caixa{{max-width:900px;padding:26px 44px 30px;border-radius:30px;background:#fff;box-shadow:0 24px 60px rgba(0,0,0,.35);text-align:center;{f}}}'
                   f'.caixa .tit{{font-size:40px;font-weight:700;color:{m};text-transform:uppercase;letter-spacing:.04em}}'
                   f'.caixa .txt{{font-size:72px;font-weight:800;color:{e};line-height:1.08}}'),
        "destaque": (f'.caixa{{max-width:940px;padding:22px 48px 28px;background:{d};box-shadow:10px 12px 0 #000;text-align:center;{f}text-transform:uppercase}}'
                     f'.caixa .tit{{font-size:38px;color:#111;letter-spacing:.05em}}'
                     f'.caixa .txt{{font-size:84px;color:#111;line-height:1.02}}'),
        "fino": (f'.caixa{{max-width:880px;padding:28px 50px 32px;background:rgba(0,0,0,.45);border:2px solid {d};text-align:center;{f}}}'
                 f'.caixa .tit{{font-family:"Montserrat",sans-serif;font-size:30px;font-weight:600;color:{d};text-transform:uppercase;letter-spacing:.32em}}'
                 f'.caixa .txt{{font-size:70px;font-weight:700;color:#fff;line-height:1.1;margin-top:8px}}'),
        "numerado": (f'.caixa{{max-width:920px;display:flex;align-items:center;gap:28px;padding:24px 40px 26px 26px;border-radius:26px;background:#fff;border-left:16px solid {m};box-shadow:0 24px 60px rgba(0,0,0,.35);{f}}}'
                     f'.caixa .num{{flex:0 0 96px;height:96px;border-radius:50%;background:{m};color:#fff;font-size:54px;font-weight:700;display:flex;align-items:center;justify-content:center}}'
                     f'.caixa .tit{{font-size:34px;font-weight:600;color:{m}}}'
                     f'.caixa .txt{{font-size:64px;font-weight:700;color:{e};line-height:1.08}}'),
        "linha": (f'.caixa{{max-width:880px;padding:34px 14px 26px;border-top:3px solid #fff;border-bottom:3px solid #fff;text-align:center;{f}}}'
                  f'.caixa .tit{{font-size:30px;font-weight:400;color:#fff;letter-spacing:.3em;text-transform:uppercase;opacity:.8}}'
                  f'.caixa .txt{{font-size:78px;font-weight:700;color:#fff;line-height:1.08}}'),
        "post-it": (f'.caixa{{max-width:760px;padding:40px 46px 46px;background:{d};box-shadow:0 18px 40px rgba(0,0,0,.25);text-align:center;{f}text-transform:uppercase;position:relative}}'
                    f'.caixa .tit{{font-size:36px;color:#333;letter-spacing:.04em}}'
                    f'.caixa .txt{{font-size:78px;color:#111;line-height:1.02}}'
                    '.caixa .fita{position:absolute;width:200px;height:48px;background:rgba(255,255,255,.65);top:-24px;left:50%;margin-left:-100px;transform:rotate(3deg)}'),
    }
    css = base + estilos[E["cartao"]]
    corpo, js = [], []
    for i, c in enumerate(cartoes):
        t, dd = float(c["t"]), float(c.get("d", 2.4))
        tit = f'<div class="tit">{esc(c.get("titulo",""))}</div>' if c.get("titulo") else ""
        miolo = f'{tit}<div class="txt">{esc(c["texto"])}</div>'
        if E["cartao"] == "numerado":
            miolo = f'<div class="num">{i + 1}</div><div>{miolo}</div>'
        if E["cartao"] == "post-it":
            miolo = '<div class="fita"></div>' + miolo
        corpo.append(f'<div id="c{i}" class="clip cartao-t" data-start="{t:.2f}" data-duration="{dd:.2f}"><div id="c{i}-x" class="caixa">{miolo}</div></div>')
        if E["cartao"] in ("destaque", "post-it"):
            rot = -3 if i % 2 == 0 else 2.5
            js.append(f'tl.fromTo("#c{i}-x",{{opacity:0,scale:.5,rotation:{rot * 4}}},{{opacity:1,scale:1,rotation:{rot},duration:.32,ease:"back.out(2.2)"}},{t:.2f});')
        elif E["cartao"] in ("fino", "linha"):
            js.append(f'tl.fromTo("#c{i}-x",{{opacity:0,y:24}},{{opacity:1,y:0,duration:.5,ease:"power2.out"}},{t:.2f});')
        elif E["cartao"] == "numerado":
            js.append(f'tl.fromTo("#c{i}-x",{{opacity:0,x:-120}},{{opacity:1,x:0,duration:.4,ease:"power3.out"}},{t:.2f});')
        else:
            js.append(f'tl.fromTo("#c{i}-x",{{opacity:0,scale:.7,y:-20}},{{opacity:1,scale:1,y:0,duration:.35,ease:"back.out(1.8)"}},{t:.2f});')
        js.append(f'tl.to("#c{i}-x",{{opacity:0,duration:.15,ease:"power2.in"}},{t+dd-0.15:.2f});')
    return scene("cartoes", css, "\n".join(corpo), "\n".join(js))
