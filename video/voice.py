"""Speaks voice/lines.txt with Kokoro (free, local), one tight file per line. Usage: voice.py VOICE SPEED OUTDIR [LINES]"""
import sys, pathlib, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
voice, speed, out = sys.argv[1], float(sys.argv[2]), pathlib.Path(sys.argv[3])
lines = pathlib.Path("voice/lines.txt").read_text().replace("ANSWER", pathlib.Path("answer.txt").read_text().strip()).splitlines()[:int(sys.argv[4]) if len(sys.argv) > 4 else None]
k = Kokoro(".cache/kokoro/model.onnx", ".cache/kokoro/voices.bin")
out.mkdir(parents=True, exist_ok=True)
total = 0
for n, line in enumerate(lines, 1):
    a, rate = k.create(line, voice=voice, speed=speed, lang="en-us")
    loud = np.where(np.abs(a) > 0.012)[0]                       # cut silence off both ends
    a = a[max(0, loud[0] - int(.02 * rate)): loud[-1] + int(.08 * rate)]
    a[-int(.03 * rate):] *= np.linspace(1, 0, int(.03 * rate))
    sf.write(out / f"v{n}.wav", a, rate); total += len(a) / rate
    print(n, round(len(a) / rate, 2), line)
print(voice, "total", round(total, 2))
