#!/bin/bash
dir=~/dotfiles/scripts
lbl_s=$'\e[1;7m Sessions \e[0m│ Windows '
lbl_w=$'\e[0m Sessions │\e[1;7m Windows \e[0m'

if [ "$(cat "$SESH_STATE" 2>/dev/null)" = windows ]; then
  next=sessions lbl=$lbl_s
else
  next=windows lbl=$lbl_w
fi
echo "$next" >"$SESH_STATE"
printf 'change-prompt(⚡  )+change-border-label(%s)+reload(%s/tmux-sesh-list.sh %s)' "$lbl" "$dir" "$next"
