"""Cut chosen chunks into a vertical 1080x1920 short with burned-in captions.

run: uv run --with mlx-whisper --with numpy python -I build_short.py --video V --chunks chunks.json --pieces pieces.json --out OUT.mp4
       [--audio ALIGNED.wav] [--frame wide|fill] [--face-x 0.5] [--cap-bottom 155] [--tail 0.5] [--work DIR]
       [--reaction R.mp4 [--reaction-start S] [--reaction-len 15] [--bg-start S] [--pip-w 470 --pip-x 574 --pip-y 80]]
pieces.json: [ {"chunk": 12}, {"chunk": 31, "from": 2, "to": 9}, ... ]  in playback order.
  "from"/"to" are word indexes inside the chunk (inclusive) for a chunk that starts or ends with words to drop.
--audio   replaces the video's sound (file is on the main video's timeline, from sync_audio.py).
--frame   wide = 0.8x zoom, blurred strips above and below (default);  fill = full-height 9:16 crop, no strips.
--reaction  opens the video with REACTION (a portrait clip, its own sound) in the top-right corner over a muted quiet stretch of the
            main video, about --reaction-len seconds, then the cut. The intro has no captions; the SRT is shifted to match.
Writes OUT.mp4 and OUT.srt (same captions).
"""
import argparse, difflib, json, os, re, subprocess
import mlx_whisper
ap = argparse.ArgumentParser()
for k in ('video', 'chunks', 'pieces', 'out'): ap.add_argument('--' + k, required=True)
ap.add_argument('--audio'); ap.add_argument('--frame', default='wide'); ap.add_argument('--face-x', type=float, default=0.5)
ap.add_argument('--cap-bottom', type=int, default=155); ap.add_argument('--tail', type=float, default=0.5)
ap.add_argument('--reaction'); ap.add_argument('--reaction-start', type=float, default=None); ap.add_argument('--reaction-len', type=float, default=15.0)
ap.add_argument('--bg-start', type=float, default=None); ap.add_argument('--pip-w', type=int, default=470); ap.add_argument('--pip-x', type=int, default=574); ap.add_argument('--pip-y', type=int, default=80)
ap.add_argument('--work', default=None); ap.add_argument('--model', default='mlx-community/whisper-large-v3-turbo')
a = ap.parse_args(); work = a.work or os.path.splitext(a.out)[0] + '_work'; os.makedirs(work, exist_ok=True)
def sh(c): subprocess.run(c, check=True)
C = json.load(open(a.chunks)); P = json.load(open(a.pieces))
dims = subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0:s=x', a.video]).decode().strip().split('x')
vw, vh = int(dims[0]), int(dims[1])
rot = subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream_side_data=rotation', '-of', 'csv=p=0', a.video]).decode().split()
if rot and abs(int(float(rot[0]))) in (90, 270): vw, vh = vh, vw
cw = min(vw, int(vh * 9 / 16) if a.frame == 'fill' else int(vh * 9 / 16 / 0.8))
cx = max(0, min(vw - cw, int(vw * a.face_x - cw / 2)))
segs = []; caps = []; t = 0.0
for n, p in enumerate(P):
    c = C[p['chunk']]; w = c['w']; i0, i1 = p.get('from', 0), p.get('to', len(w) - 1)
    s = (w[i0][1] if 'from' in p else c['a']) - 0.04; e = (w[i1][2] if 'to' in p else c['b']) + (0.12 if 'to' in p else 0.15)
    if p['chunk'] + 1 < len(C): e = min(e, C[p['chunk'] + 1]['a'] - 0.02)
    s = max(0, s)
    if n == len(P) - 1: e = (w[i1][2] if 'to' in p else c['b']) + a.tail
    d = e - s; segs.append((s, e))
    ws = []
    for x, ws_, we_ in w[i0:i1 + 1]:
        if x.startswith('-') and ws: ws[-1][0] += x; ws[-1][2] = we_
        else: ws.append([x, ws_, we_])
    for x, ws_, we_ in ws:
        s2 = min(max(ws_, s), e - 0.1); e2 = min(max(we_, s2 + 0.15), e); caps.append([t + s2 - s, t + e2 - s, x])
    t += d
fc = []; lab = []
for n, (s, e) in enumerate(segs):
    d = e - s
    if a.frame == 'fill': v = f"crop={cw}:{vh}:{cx}:0,scale=1080:1920:flags=lanczos,fps=30[v{n}]"
    else: v = (f"crop={cw}:{vh}:{cx}:0,fps=30,split[ba{n}][bb{n}];[ba{n}]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=30:5[bg{n}];"
               f"[bb{n}]scale=1080:-2:flags=lanczos[fg{n}];[bg{n}][fg{n}]overlay=0:(H-h)/2[v{n}]")
    fc.append(f"[0:v]trim={s:.3f}:{e:.3f},setpts=PTS-STARTPTS,{v}")
    fc.append(f"[{1 if a.audio else 0}:a]atrim={s:.3f}:{e:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.01,afade=t=out:st={d - 0.02:.3f}:d=0.02[a{n}]")
    lab.append(f"[v{n}][a{n}]")
fc.append(''.join(lab) + f"concat=n={len(segs)}:v=1:a=1[v][a]")
open(work + '/fc.txt', 'w').write(';\n'.join(fc))
ins = ['-i', a.video] + (['-i', a.audio] if a.audio else [])
pre = work + '/pre.mp4'
sh(['ffmpeg', '-v', 'error', '-y', *ins, '-filter_complex_script', work + '/fc.txt', '-map', '[v]', '-map', '[a]', pre])
# punctuation: one pass over the cut audio, copied onto the timed words
r = mlx_whisper.transcribe(pre, path_or_hf_repo=a.model, language='en', condition_on_previous_text=False)
P_ = [x for s in r['segments'] for x in s['text'].split()]
nz = lambda x: re.sub(r'[^a-z0-9]', '', x.lower())
sm = difflib.SequenceMatcher(None, [nz(c[2]) for c in caps], [nz(x) for x in P_], autojunk=False)
for i, j, n in sm.get_matching_blocks():
    for k in range(n): caps[i + k][2] = P_[j + k]
LC = {'lead', 'leak', 'leet', 'lete', 'lee', 'leed'}
fixed = []
for c in caps:
    w = re.sub(r'[^a-z]', '', c[2].lower())
    if fixed and re.sub(r'[^a-z]', '', fixed[-1][2].lower()) in LC and w.startswith('code'):
        fixed[-1][2] = 'LeetCode' + re.sub(r'^[A-Za-z]+', '', c[2]); fixed[-1][1] = c[1]
    elif w in ('leetcode', 'leetcodes'): c[2] = 'LeetCode' + re.sub(r'^[A-Za-z]+', '', c[2]); fixed.append(c)
    else: fixed.append(c)
caps = fixed
# group: <=3 words, <=16 chars, one line; break on pause, and on . ? ! , once the group has 2 words
G = []; g = []
for c in caps:
    if g and (c[0] - g[-1][1] > 0.35 or len(g) == 3 or len(' '.join(x[2] for x in g + [c])) > 16 or (g[-1][2][-1:] in '.?!,' and len(g) >= 2)): G.append(g); g = []
    g.append(c)
if g: G.append(g)
ev = []
for k, g in enumerate(G):
    s0 = max(0, g[0][0] - 0.04); nxt = max(0, G[k + 1][0][0] - 0.04) if k + 1 < len(G) else 1e9
    ev.append((s0, min(max(g[-1][1] + 0.2, s0 + 0.55), nxt), ' '.join(x[2] for x in g)))
INTRO = 0.0
if a.reaction:
    rd = subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height:stream_side_data=rotation', '-of', 'json', a.reaction]).decode()
    rs_ = json.loads(rd)['streams'][0]; rw_, rh_ = rs_['width'], rs_['height']
    if abs(int(rs_.get('side_data_list', [{}])[0].get('rotation', 0))) in (90, 270): rw_, rh_ = rh_, rw_
    rseg = mlx_whisper.transcribe(a.reaction, path_or_hf_repo=a.model, language='en', condition_on_previous_text=False)['segments']
    rs = a.reaction_start if a.reaction_start is not None else max(0, rseg[0]['start'] - 0.2)
    ends = [x['end'] for x in rseg if rs + a.reaction_len - 3 < x['end'] < rs + a.reaction_len + 3]
    INTRO = (min(ends, key=lambda x: abs(x - rs - a.reaction_len)) + 0.1 if ends else rs + a.reaction_len) - rs
    bg = a.bg_start
    if bg is None:  # quietest stretch of the main video before the first kept word
        import numpy as np
        raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', a.video, '-vn', '-ac', '1', '-ar', '16000', '-f', 's16le', '-']); env = np.abs(np.frombuffer(raw, dtype=np.int16).astype(float))
        env = env[:len(env) // 160 * 160].reshape(-1, 160).mean(1); win = int(INTRO * 100); lim = int(segs[0][0] * 100) - win
        bg = min(range(100, max(101, lim), 50), key=lambda k: env[k:k + win].mean()) / 100
    ph = round(a.pip_w * rh_ / rw_)
    if a.frame == 'fill': bgv = f"crop={cw}:{vh}:{cx}:0,scale=1080:1920:flags=lanczos,fps=30[iv]"
    else: bgv = (f"crop={cw}:{vh}:{cx}:0,fps=30,split[ba][bb];[ba]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=30:5[bg];"
                 f"[bb]scale=1080:-2:flags=lanczos[fg];[bg][fg]overlay=0:(H-h)/2[iv]")
    ifc = (f"[0:v]trim={bg:.3f}:{bg + INTRO:.3f},setpts=PTS-STARTPTS,{bgv};[1:v]trim={rs:.3f}:{rs + INTRO:.3f},setpts=PTS-STARTPTS,scale={a.pip_w}:{ph},fps=30[sp];"
           f"[iv][sp]overlay={a.pip_x}:{a.pip_y}:shortest=1[vo];[1:a]atrim={rs:.3f}:{rs + INTRO:.3f},asetpts=PTS-STARTPTS[ao]")
    open(work + '/ifc.txt', 'w').write(ifc)
    sh(['ffmpeg', '-v', 'error', '-y', '-i', a.video, '-i', a.reaction, '-filter_complex_script', work + '/ifc.txt', '-map', '[vo]', '-map', '[ao]', work + '/intro.mp4'])
    print('intro', round(INTRO, 1), 's; reaction from', round(rs, 2), '; background from', bg)
ts = lambda s: f"{int(s // 3600)}:{int(s % 3600 // 60):02d}:{s % 60:05.2f}"
st = lambda s: f"{int(round(s * 1000)) // 3600000:02d}:{int(round(s * 1000)) % 3600000 // 60000:02d}:{int(round(s * 1000)) % 60000 // 1000:02d},{int(round(s * 1000)) % 1000:03d}"
ev = [(s + INTRO, e + INTRO, tx) for s, e, tx in ev]
ass = ("[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\n[V4+ Styles]\nFormat: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding\n"
       "Style: D,Helvetica Neue,86,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,1,0,0,0,100,100,0,0,1,9,2,2,60,60,0,1\n[Events]\nFormat: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n")
ass += ''.join(f"Dialogue: 0,{ts(s)},{ts(e)},D,,0,0,0,,{{\\an2\\pos(540,{1920 - a.cap_bottom})\\q2}}{tx.upper()}\n" for s, e, tx in ev)
open(work + '/caps.ass', 'w').write(ass)
open(os.path.splitext(a.out)[0] + '.srt', 'w').write(''.join(f"{i + 1}\n{st(s)} --> {st(e)}\n{tx}\n\n" for i, (s, e, tx) in enumerate(ev)))
enc = ['-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', a.out]
LN = 'loudnorm=I=-14:TP=-1.5:LRA=11'
if a.reaction:
    fmt = 'aresample=48000,aformat=channel_layouts=stereo'
    sh(['ffmpeg', '-v', 'error', '-y', '-i', work + '/intro.mp4', '-i', pre, '-filter_complex',
        f"[0:a]{fmt}[a0];[1:a]{fmt}[a1];[0:v][a0][1:v][a1]concat=n=2:v=1:a=1[v][a];[v]ass={work}/caps.ass[vo];[a]{LN}[ao]", '-map', '[vo]', '-map', '[ao]', *enc])
else:
    sh(['ffmpeg', '-v', 'error', '-y', '-i', pre, '-vf', f'ass={work}/caps.ass', '-af', LN, *enc])
print('done', a.out, f'{t + INTRO:.1f}s', len(ev), 'captions; frame', a.frame, f'crop {cw}x{vh}@{cx}')
