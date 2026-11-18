#!/bin/bash
verb="$1"
line="$2"
icon='▣'

if [[ $line == "$icon "* ]]; then
  read -r _ idx _ <<<"$line"
  target="=$SESH_CUR:$idx"
  case "$verb" in
    kill)
      printf 'Kill window %s? [y/N] ' "$idx"
      read -rn1 a
      [[ $a == [yY] ]] && tmux kill-window -t "$target"
      ;;
    rename)
      printf 'Rename window %s to: ' "$idx"
      read -r new
      [ -n "$new" ] && tmux rename-window -t "$target" "$new"
      ;;
  esac
else
  name="${line#* }"
  case "$verb" in
    kill)
      printf "Kill session '%s'? [y/N] " "$name"
      read -rn1 a
      [[ $a == [yY] ]] && tmux kill-session -t "=$name"
      ;;
    rename)
      printf "Rename '%s' to: " "$name"
      read -r new
      [ -n "$new" ] && tmux rename-session -t "=$name" "$new"
      ;;
  esac
fi
exit 0
