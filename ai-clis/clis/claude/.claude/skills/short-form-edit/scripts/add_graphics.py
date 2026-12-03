"""Overlay still graphics on a finished short. Appear and disappear instantly, top of the frame, clear of the face and the captions.

run: python3 add_graphics.py SHORT.mp4 specs.json OUT.mp4
specs.json: [ {"png": "g1.png", "start": 4.4, "end": 9.0}, ... ]  (output seconds; PNGs from gfxlib.py, 1000 px wide)
"""
import json, os, subprocess, sys
src, specs, out = sys.argv[1:4]; G = json.load(open(specs))
ins = []; fc = []; last = '[0:v]'
for i, g in enumerate(G):
    ins += ['-loop', '1', '-framerate', '30', '-i', g['png']]
    fc.append(f"{last}[{i + 1}:v]overlay=40:40:shortest=1:enable='between(t,{g['start']},{g['end']})'[o{i}]"); last = f'[o{i}]'
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, *ins, '-filter_complex', ';'.join(fc), '-map', last, '-map', '0:a', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18',
                '-pix_fmt', 'yuv420p', '-c:a', 'copy', '-movflags', '+faststart', out], check=True)
print('wrote', out)
