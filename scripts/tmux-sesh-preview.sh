#!/bin/bash
n="$1"

if ! tmux has-session -t "=$n" 2>/dev/null; then
  exec sesh preview "$n"
fi

tmux capture-pane -p -t "=$n:^" | python3 -c '
import os, sys
w = int(os.environ.get("FZF_PREVIEW_COLUMNS", 80))
h = int(os.environ.get("FZF_PREVIEW_LINES", 40))
lines = sys.stdin.read().split("\n")
body = [l for l in lines if l.strip()]
indent = min((len(l) - len(l.lstrip(" ")) for l in body), default=0)
cut = [l[indent:indent + w] for l in lines]
while cut and not cut[0].strip():
    cut.pop(0)
for l in cut[:h]:
    print(l)
'
