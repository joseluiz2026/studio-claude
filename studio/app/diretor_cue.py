"""Trilha do MODO DIRETOR: música original (Sol maior) + um efeito sonoro para cada acontecimento do plano de cenas.
Os acontecimentos vêm do --timeline (gerado por diretor.eventos_som)."""
from sfx.synth import blip, chime, click, envelope, impact, pad, pop, riser, scratch, whoosh

# 🔊 conjuntos de efeitos sonoros: o mesmo acontecimento soa diferente em cada vídeo
# p = afinação, wl/wf = duração/brilho dos whooshes, imp = força dos impactos, clk = tom dos cliques, scr = risco, g = volume geral
KITS = {
    "classico": {"p": 1.0, "wl": 1.0, "wf": 1.0, "imp": 1.0, "clk": 1.0, "scr": 1.0, "g": 1.0},
    "cristal":  {"p": 1.5, "wl": 0.8, "wf": 1.4, "imp": 0.45, "clk": 1.3, "scr": 0.0, "g": 0.9},
    "grave":    {"p": 0.75, "wl": 1.3, "wf": 0.7, "imp": 1.35, "clk": 0.7, "scr": 1.0, "g": 1.0},
    "suave":    {"p": 1.0, "wl": 1.5, "wf": 0.8, "imp": 0.35, "clk": 0.8, "scr": 0.0, "g": 0.6},
    "vento":    {"p": 1.122, "wl": 1.8, "wf": 0.6, "imp": 0.55, "clk": 0.9, "scr": 0.0, "g": 0.85},
    "madeira":  {"p": 0.89, "wl": 0.7, "wf": 1.2, "imp": 0.8, "clk": 0.55, "scr": 0.6, "g": 0.95},
}

TIMELINE = "trilha_tempos.json"
OUT = "trilha.wav"
TARGET_LUFS = -14.0
BEAT = 60 / 84
BAR = 4 * BEAT
PADS = [[98.0, 196.0, 246.94, 293.66, 369.99], [82.41, 164.81, 196.0, 246.94, 293.66],
        [65.41, 130.81, 196.0, 246.94, 329.63], [73.42, 146.83, 220.0, 293.66, 369.99]]
ARPS = [[392.0, 493.88, 587.33, 739.99], [329.63, 392.0, 493.88, 587.33],
        [329.63, 392.0, 493.88, 523.25], [293.66, 440.0, 587.33, 659.25]]
BASS = [98.0, 82.41, 65.41, 73.42]
ORDER = [0, 1, 2, 3, 2, 1, 2, 3]
LETRAS = [392, 440, 493.88, 587.33, 659.25, 739.99, 783.99, 880, 987.77, 1174.66, 1318.5, 1567.98]
SUBIDA = [587.33, 659.25, 739.99, 783.99, 880.0]


def musica(mix, ini, fim, dur, clima):
    if fim - ini < 2:
        return
    d = dur - ini
    vol = envelope([(0, 0), (1.2, 0.75), (4, 1.0), (d - 2.2, 1.0), (d, 0)])
    bars = int(d / BAR) + 1
    chords = [(b * BAR, PADS[b % 4]) for b in range(bars) if ini + b * BAR < fim] + [(fim - ini, PADS[0])]
    l, r = pad(d, chords, volume=vol, tremolo=0.3)
    mix.put_stereo(ini, l, r, gain=0.03)
    arp = 0.018 if clima == "neutro" else 0.026
    for b in range(bars):
        t0 = ini + b * BAR
        if t0 >= fim:
            break
        ch = b % 4
        for i, idx in enumerate(ORDER):
            t = t0 + i * BEAT / 2
            if t < fim and (b >= 1 or i % 2 == 0):
                mix.put(t, blip(ARPS[ch][idx], dur=0.5, tau=0.13), arp * (0.8 if i % 2 else 1), -0.35 if i % 2 else 0.35)
        if b >= 2:
            for beat in (0, 2):
                t = t0 + beat * BEAT
                if t < fim:
                    mix.put(t, blip(BASS[ch], dur=1.0, tau=0.35), 0.085)
    mix.put(fim, blip(98.0, dur=3.0, tau=1.1), 0.08)
    mix.put(fim + 0.5, chime([196.0, 392.0, 493.88, 587.33, 783.99], dur=min(4.5, dur - fim), tau=1.6), 0.05)


def score(mix, tl):
    K = KITS.get(tl.get('kit') or 'classico', KITS['classico'])
    P = lambda f: f * K['p']
    put = lambda t, som, g, *a: mix.put(t, som, g * K['g'], *a)
    dur, fim = tl["duration"], tl["final"]
    if not tl.get("sem_musica"):   # sem_musica = vai entrar uma faixa da biblioteca MUSICAS
        musica(mix, tl.get("inicio", 0.0), fim, dur, tl.get("clima", "quente"))
    for e in tl["eventos"]:
        t, s, j = max(0.0, e["t"]), e["s"], e.get("j", 0)
        if t >= dur:
            continue
        if s == "falha":
            put(t, blip(P(55.0), dur=0.5, tau=0.18), 0.22)
            put(t, click(P(900) * K['clk'], dur=0.06), 0.12, -0.3)
            put(t + 0.02, click(P(4200) * K['clk'], dur=0.03), 0.08, 0.4)
            put(max(0, t - 0.08), whoosh(0.18 * K['wl'], 3000 * K['wf'], 800 * K['wf'], peak=0.7), 0.08)
        elif s == "tique":
            x = t
            while x < e["ate"] - 0.05:
                put(x, click(P(3200) * K['clk'], dur=0.025), 0.05, 0.3)
                x += max(0.09, 0.2 - (x - t) * 0.025)
        elif s == "impacto":
            put(t, impact(1.6), 0.45 * K['imp'])
        elif s == "subida":
            put(t, riser(e.get("dur", 0.85), 200, 3000), 0.09)
        elif s == "brilho":
            put(t, chime([P(x) for x in [392.0, 493.88, 587.33, 783.99]], dur=2.6, tau=1.1), 0.06)
        elif s == "letra":
            put(t, blip(P(LETRAS[j % len(LETRAS)]), dur=0.4, tau=0.1), 0.035)
        elif s == "risco":
            put(t, scratch(1.2), 0.05 * K['scr'])
        elif s == "whoosh_desce":
            put(t, whoosh(0.55 * K['wl'], 3500 * K['wf'], 500 * K['wf'], peak=0.3), 0.11)
        elif s == "whoosh_sobe":
            put(t, whoosh(0.5 * K['wl'], 400 * K['wf'], 3000 * K['wf'], peak=0.5), 0.1)
        elif s == "whoosh_suave":
            put(t, whoosh(0.7 * K['wl'], 500 * K['wf'], 2000 * K['wf'], peak=0.5), 0.06)
        elif s == "whoosh_longo":
            put(t, whoosh(1.2 * K['wl'], 400 * K['wf'], 2000 * K['wf'], peak=0.6), 0.08)
        elif s == "chicote":
            put(t, whoosh(0.34 * K['wl'], 800 * K['wf'], 5000 * K['wf'], peak=0.25), 0.13, [-0.4, 0.0, 0.4][j % 3])
        elif s == "pop":
            put(t, pop(P(700 + (j % 5) * 160), P(1200 + (j % 5)) * 160), 0.13)
            put(t + 0.01, blip(P(SUBIDA[j % 5]), dur=0.4, tau=0.1), 0.04)
        elif s == "click":
            put(t, click(P(1500) * K['clk'], dur=0.05), 0.08)
        elif s == "contagem":
            x, k = t, 0
            while x < e["ate"]:
                put(x, click(P(2000 + k * 60) * K['clk'], dur=0.03), 0.05)
                x += 0.07; k += 1
            put(e["ate"], pop(P(900), P(1500)), 0.14)
        elif s == "queda":
            put(max(0, t - 0.35), whoosh(0.4 * K['wl'], 2500 * K['wf'], 400 * K['wf'], peak=0.8), 0.09)
            put(t + 0.05, impact(0.8), 0.22 * K['imp'])
        elif s == "final":
            put(t, impact(1.4), 0.25 * K['imp'])
            put(t, chime([P(x) for x in [196.0, 293.66, 392.0, 493.88]], dur=3.0, tau=1.3), 0.06)
