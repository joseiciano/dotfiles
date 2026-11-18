#!/bin/bash
mode="${1:-$(cat "$SESH_STATE" 2>/dev/null)}"
shift 2>/dev/null

case "$mode" in
  windows) tmux list-windows -t "=$SESH_CUR" -F '▣ #I #{?#{!=:#W,},#W,#{b:pane_current_path}}#{?window_active, *,}' ;;
  *) sesh list "$@" --icons ;;
esac
