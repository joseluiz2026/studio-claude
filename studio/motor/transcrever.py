"""Transcrição palavra por palavra, grátis, no próprio computador (faster-whisper; roda em processador sem AVX2).
Uso: py -3 transcrever.py <voz.wav> <saida.json>   ->   [{"text","start","end"}, ...]
"""
import json, os, sys

entrada, saida = sys.argv[1], sys.argv[2]
from faster_whisper import WhisperModel

modelos = os.path.join(os.path.dirname(os.path.abspath(__file__)), "whisper-modelos")
modelo = WhisperModel("small", device="cpu", compute_type="int8", download_root=modelos, cpu_threads=4)
import subprocess, numpy as np   # áudio lido pelo ffmpeg (16 kHz mono), sem depender do leitor do faster-whisper
bruto = subprocess.run(["ffmpeg", "-v", "error", "-i", entrada, "-f", "s16le", "-ac", "1", "-ar", "16000", "-"], capture_output=True, check=True).stdout
audio = np.frombuffer(bruto, np.int16).astype(np.float32) / 32768.0
trechos, _ = modelo.transcribe(audio, language="pt", word_timestamps=True, beam_size=5, vad_filter=False)
palavras = []
for tr in trechos:
    for w in tr.words or []:
        t = w.word.strip()
        if t:
            palavras.append({"text": t, "start": round(w.start, 3), "end": round(w.end, 3)})
json.dump(palavras, open(saida, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("palavras:", len(palavras))
