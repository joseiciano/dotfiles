"""Transcribe a recording in short chunks split at silences. Chunk word times are accurate; a single pass over the
whole file stretches words across pauses and drops or merges repeated phrases.

run: uv run --with mlx-whisper --with numpy python -I transcribe_chunks.py AUDIO_OR_VIDEO OUT_DIR [--start S] [--end E]
writes OUT_DIR/chunks.json = [{"a":..,"b":..,"w":[[word,start,end],...]}, ...] (source seconds) and prints one line per chunk.
Use the audio that will be in the final video (the aligned override audio when there is one).
"""
import argparse, json, os, re, subprocess
import mlx_whisper
ap = argparse.ArgumentParser(); ap.add_argument('media'); ap.add_argument('out')
ap.add_argument('--start', type=float, default=0); ap.add_argument('--end', type=float, default=None)
ap.add_argument('--model', default='mlx-community/whisper-large-v3-turbo'); ap.add_argument('--noise', default='-33dB')
a = ap.parse_args(); os.makedirs(a.out, exist_ok=True); wav = a.out + '/all.wav'
dur_in = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', a.media]))
end = min(a.end or dur_in, dur_in); span = end - a.start
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(a.start), '-t', str(span), '-i', a.media, '-vn', '-ac', '1', '-ar', '16000', wav], check=True)
log = subprocess.run(['ffmpeg', '-hide_banner', '-i', wav, '-af', f'silencedetect=n={a.noise}:d=0.3', '-f', 'null', '-'], capture_output=True, text=True).stderr
nums = [float(x) for x in re.findall(r'silence_(?:start|end): ([0-9.]+)', log)]
sil = []; cur = None
for m in re.finditer(r'silence_(start|end): ([0-9.]+)', log):
    if m.group(1) == 'start': cur = float(m.group(2))
    elif cur is not None: sil.append((cur, float(m.group(2)))); cur = None
if cur is not None: sil.append((cur, span))
iv = []; t = 0.0
for s, e in sil:
    if s > t + 0.05: iv.append((t, s))
    t = e
if span > t + 0.05: iv.append((t, span))
chunks = []
for i, (s, e) in enumerate(iv):
    c0, c1 = max(0, s - 0.25), min(span, e + 0.25)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{c0:.3f}', '-t', f'{c1 - c0:.3f}', '-i', wav, a.out + '/c.wav'], check=True)
    r = mlx_whisper.transcribe(a.out + '/c.wav', path_or_hf_repo=a.model, language='en', word_timestamps=True, condition_on_previous_text=False)
    ws = [[w['word'].strip(), round(a.start + c0 + w['start'], 3), round(a.start + c0 + w['end'], 3)] for sg in r['segments'] for w in sg['words']]
    chunks.append({'a': round(a.start + s, 3), 'b': round(a.start + e, 3), 'w': ws})
    print(f"{i:3d} {a.start + s:7.2f}-{a.start + e:7.2f}  {' '.join(w[0] for w in ws)}", flush=True)
json.dump(chunks, open(a.out + '/chunks.json', 'w'))
print('wrote', a.out + '/chunks.json', len(chunks), 'chunks')
