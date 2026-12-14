# 🎵 Aumenta a biblioteca MUSICAS com músicas grátis de domínio público (CC0) — Openverse (Freesound e outros acervos).
# Uso: py -3 baixar_musicas.py [quantas por clima, padrão 6]
# Só CC0/domínio público (uso comercial liberado, sem crédito obrigatório). Créditos vão para MUSICAS\CREDITOS E LICENCAS.txt.
import json, os, re, subprocess, sys, time, urllib.parse

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAIZ = os.path.join(BASE, "MUSICAS")
CRED = os.path.join(RAIZ, "CREDITOS E LICENCAS.txt")
BUSCAS = {
    "emocionante": ["emotional piano", "sad piano", "cinematic piano", "emotional strings", "nostalgic", "melancholy piano"],
    "calma": ["ambient piano", "acoustic guitar calm", "relaxing music", "peaceful background", "soft guitar"],
    "alegre": ["happy acoustic", "ukulele", "upbeat background music", "folk guitar happy"],
    "suspense": ["dark ambient music", "tension music", "suspense music"],
}
RUIM = re.compile(r"\b(sfx|effect|hit|whoosh|explosion|kick|snare|drum ?loop|one ?shot|sample|note|chord|stinger|riser|impact|noise|vocal|voice|siren|alarm)\b", re.I)


def curl(url, destino=None):
    cmd = ["curl", "-sL", "--max-time", "90", "-A", "video-studio/1.0", url] + (["-o", destino] if destino else [])
    r = subprocess.run(cmd, capture_output=True)
    return r.stdout


def analisar(f):
    """Duração e volume médio; descarta faixa muda, curta demais ou com muito silêncio."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", f, "-af", "volumedetect,silencedetect=noise=-45dB:d=1.5", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    dur = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
    seg = int(dur.group(1)) * 3600 + int(dur.group(2)) * 60 + float(dur.group(3)) if dur else 0
    media = float((re.search(r"mean_volume: (-?[\d.]+)", r.stderr) or [0, -99])[1])
    silencio = sum(float(x) for x in re.findall(r"silence_duration: ([\d.]+)", r.stderr))
    return seg, media, silencio


def main():
    quantas = int(sys.argv[1]) if len(sys.argv) > 1 else 6
    cred = open(CRED, encoding="utf-8").read() if os.path.exists(CRED) else ""
    novos = []
    for clima, buscas in BUSCAS.items():
        d = os.path.join(RAIZ, clima); os.makedirs(d, exist_ok=True)
        feitos = 0
        vistos = set()
        for q in buscas:
            if feitos >= quantas:
                break
            url = "https://api.openverse.org/v1/audio/?" + urllib.parse.urlencode({"q": q, "license": "cc0,pdm", "page_size": 20})
            try:
                res = json.loads(curl(url) or b"{}").get("results") or []
            except Exception:
                res = []
            time.sleep(2)   # Openverse sem conta bloqueia muitas buscas seguidas
            for r in res:
                if feitos >= quantas:
                    break
                dur = (r.get("duration") or 0) / 1000
                titulo = re.sub(r"[\\/:*?\"<>|]+", " ", r.get("title") or "").strip()[:45]
                if not (50 <= dur <= 300) or RUIM.search(titulo) or r["id"] in vistos or r.get("foreign_landing_url", "") in cred:
                    continue
                vistos.add(r["id"])
                destino = os.path.join(d, titulo + ".mp3")
                if os.path.exists(destino):
                    continue
                tmp = destino + ".tmp"
                curl(r["url"], tmp)
                try:
                    seg, media, silencio = analisar(tmp)
                except Exception:
                    seg, media, silencio = 0, -99, 99
                if seg < 45 or media < -32 or silencio > seg * 0.15:
                    os.remove(tmp) if os.path.exists(tmp) else None
                    continue
                subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", tmp, "-af", "loudnorm=I=-16:TP=-1.5",
                                "-ar", "44100", "-b:a", "192k", destino])
                os.remove(tmp)
                if not os.path.exists(destino):
                    continue
                linha = f"{clima}/{titulo}.mp3 | {r['license'].upper()} | autor: {r.get('creator', '')} | {r.get('foreign_landing_url', '')}"
                novos.append(linha); feitos += 1
                print("+", linha, f"({seg:.0f}s)", flush=True)
    if novos:
        open(CRED, "a", encoding="utf-8").write("\n" + "\n".join(novos) + "\n")
    print(f"PRONTO: {len(novos)} músicas novas.")


if __name__ == "__main__":
    main()
