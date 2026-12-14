"""Trilha calma genérica do Estúdio (sol maior, 84 bpm) + whoosh nos cortes e pop nos cartões. Tempos vêm do --timeline."""
from sfx.synth import blip, envelope, pad, pop, whoosh

TIMELINE = "trilha_tempos.json"
OUT = "trilha.wav"
TARGET_LUFS = -14.0
BEAT = 60 / 84
BAR = 4 * BEAT
PADS = [[196.0, 246.94, 293.66, 369.99], [164.81, 196.0, 246.94, 293.66],
        [130.81, 196.0, 246.94, 329.63], [146.83, 220.0, 293.66, 369.99]]
ARPS = [[392.0, 493.88, 587.33, 739.99], [329.63, 392.0, 493.88, 587.33],
        [329.63, 392.0, 493.88, 523.25], [293.66, 440.0, 587.33, 659.25]]
BASS = [98.0, 82.41, 65.41, 73.42]
ORDER = [0, 2, 1, 3, 2, 1]

def score(mix, tl):
    dur = tl["duration"]; end = tl["final"]
    vol = envelope([(0, 0), (1.0, 1), (dur - 2.0, 1), (dur, 0)])
    bars = int(dur / BAR) + 1
    chords = [(b * BAR, PADS[b % 4]) for b in range(bars) if b * BAR < end] + [(end, PADS[0])]
    mix.put_stereo(0, *pad(dur, chords, volume=vol, tremolo=0.25), gain=0.03)
    step = BAR / len(ORDER)
    for b in range(bars):
        t0 = b * BAR
        if t0 >= end: break
        ch = b % 4
        for i, idx in enumerate(ORDER):
            t = t0 + i * step
            if t < end:
                mix.put(t, blip(ARPS[ch][idx], dur=0.6, tau=0.16), 0.022, -0.3 if i % 2 else 0.3)
        if b >= 1:
            mix.put(t0, blip(BASS[ch], dur=1.6, tau=0.5), 0.07)
    mix.put(end, blip(98.0, dur=3.5, tau=1.2), 0.07)
    for t in tl["whoosh"]:
        mix.put(t - 0.12, whoosh(0.45, 500, 2600, peak=0.5), 0.05)
    for t in tl["pop"]:
        mix.put(t + 0.03, pop(800, 1200), 0.09)
