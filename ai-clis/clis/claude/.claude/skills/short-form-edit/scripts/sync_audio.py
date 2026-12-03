"""Align a second recording's audio to the main video's timeline.

run: uv run --with numpy python -I sync_audio.py MAIN_VIDEO OTHER_MEDIA OUT.wav
OUT.wav is OTHER's audio, shifted and trimmed so OUT time t == MAIN video time t (48 kHz mono).
Prints the offset (OTHER time = MAIN time + offset) and a drift check at three places in the clip.
"""
import subprocess, sys, tempfile, os, wave
import numpy as np
from numpy.fft import rfft, irfft
main, other, out = sys.argv[1:4]
tmp = tempfile.mkdtemp()
def wav16(src, dst): subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-vn', '-ac', '1', '-ar', '16000', dst], check=True)
def load(p): w = wave.open(p); return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(float)
wav16(main, tmp + '/m.wav'); wav16(other, tmp + '/o.wav'); M, O = load(tmp + '/m.wav'), load(tmp + '/o.wav')
def xcorr(x, y):  # lag of x inside y, in samples (y[lag:] ~ x)
    x = x - x.mean(); y = y - y.mean(); n = 1 << int(np.ceil(np.log2(len(x) + len(y))))
    c = irfft(rfft(y, n) * np.conj(rfft(x, n)), n)[:len(y)]; return int(np.argmax(c)), float(c.max() / (np.linalg.norm(x) * np.linalg.norm(y) + 1e-9))
env = lambda a: np.abs(a[:len(a) // 160 * 160]).reshape(-1, 160).mean(1)
EM, EO = env(M), env(O)
def offset_at(t0, span=20):  # offset of the window M[t0:t0+span] inside O (seconds), coarse on envelope then fine on samples
    x = EM[int(t0 * 100):int((t0 + span) * 100)]
    lag, _ = xcorr(x, EO); coarse = lag / 100 - t0
    lo = max(0, int((t0 + coarse - 0.5) * 16000)); xs = M[int(t0 * 16000):int((t0 + span) * 16000)]
    ys = O[lo:lo + int(span * 16000) + 16000]; l2, score = xcorr(xs, ys)
    return (lo + l2) / 16000 - t0, score
dur = len(M) / 16000; pts = [min(max(2, dur * f), dur - 22) for f in (0.15, 0.5, 0.85)]
offs = [offset_at(t) for t in pts]
for t, (o, s) in zip(pts, offs): print(f'main t={t:6.1f}s offset={o:+.3f}s match={s:.2f}')
off = offs[1][0]; drift = max(o for o, _ in offs) - min(o for o, _ in offs)
print(f'offset {off:+.3f}s, spread across clip {drift * 1000:.0f} ms' + ('  WARNING: drift, the two recordings run at different speeds' if drift > 0.05 else ''))
af = ['-af', f'adelay={int(-off * 1000)}:all=1'] if off < 0 else []
ss = ['-ss', f'{off:.3f}'] if off >= 0 else []
subprocess.run(['ffmpeg', '-v', 'error', '-y', *ss, '-i', other, '-vn', '-ac', '1', '-ar', '48000', *af, '-t', f'{dur:.3f}', out], check=True)
print('wrote', out)
