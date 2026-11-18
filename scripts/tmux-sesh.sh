#!/bin/bash

main() {
  local dir=~/dotfiles/scripts
  local keys='j,k,g,G,q,i,x,r,h,l,left,right,/'
  local lbl_s=$'\e[1;7m Sessions \e[0m│ Windows '
  local lbl_w=$'\e[0m Sessions │\e[1;7m Windows \e[0m'

  local start="${1:-sessions}"
  local lbl_start="$lbl_s"
  [ "$start" = windows ] && lbl_start="$lbl_w"

  export SESH_CUR
  SESH_CUR=$(tmux display-message -p '#S')
  export SESH_STATE
  SESH_STATE=$(mktemp)
  echo "$start" > "$SESH_STATE"
  trap 'rm -f "$SESH_STATE"' EXIT

  local sel
  sel=$(
    "$dir/tmux-sesh-list.sh" "$start" | fzf-tmux -p 90%,90% \
      --no-sort --ansi --border-label "$lbl_start" --border-label-pos 3 --prompt '⚡  ' \
      --header '  tab/h/l switch  j/k move  / search  r rename  x kill  q quit | ^a all ^t tmux ^g configs ^x zoxide ^f find' \
      --no-input --layout reverse \
      --bind "tab:transform:$dir/tmux-sesh-toggle.sh" --bind "btab:transform:$dir/tmux-sesh-toggle.sh" \
      --bind "j:down,k:up,g:first,G:last,q:abort,i:show-input+unbind($keys)" \
      --bind "/:show-input+unbind($keys)" \
      --bind "esc:transform:[ \"\$FZF_INPUT_STATE\" = hidden ] && echo abort || echo \"hide-input+clear-query+rebind($keys)\"" \
      --bind "h,left:execute-silent(echo sessions > \"\$SESH_STATE\")+change-border-label($lbl_s)+reload($dir/tmux-sesh-list.sh sessions)" \
      --bind "l,right:execute-silent(echo windows > \"\$SESH_STATE\")+change-border-label($lbl_w)+reload($dir/tmux-sesh-list.sh windows)" \
      --bind "r:execute($dir/tmux-sesh-action.sh rename {})+reload($dir/tmux-sesh-list.sh)" \
      --bind "x:execute($dir/tmux-sesh-action.sh kill {})+reload($dir/tmux-sesh-list.sh)" \
      --bind "ctrl-a:execute-silent(echo sessions > \"\$SESH_STATE\")+change-border-label($lbl_s)+change-prompt(⚡  )+reload($dir/tmux-sesh-list.sh sessions)" \
      --bind "ctrl-t:execute-silent(echo sessions > \"\$SESH_STATE\")+change-border-label($lbl_s)+change-prompt(🪟  )+reload($dir/tmux-sesh-list.sh sessions -t)" \
      --bind "ctrl-g:execute-silent(echo sessions > \"\$SESH_STATE\")+change-border-label($lbl_s)+change-prompt(⚙️  )+reload($dir/tmux-sesh-list.sh sessions -c)" \
      --bind "ctrl-x:execute-silent(echo sessions > \"\$SESH_STATE\")+change-border-label($lbl_s)+change-prompt(📁  )+reload($dir/tmux-sesh-list.sh sessions -z)" \
      --bind "ctrl-f:execute-silent(echo sessions > \"\$SESH_STATE\")+change-border-label($lbl_s)+change-prompt(🔎  )+reload(fd -H -d 2 -t d -E .Trash . ~)" \
      --preview-window 'down:60%,nowrap' \
      --preview "$dir/tmux-sesh-preview.sh {}"
  )

  [ -z "$sel" ] && return

  if [[ $sel == '▣ '* ]]; then
    local idx
    read -r _ idx _ <<<"$sel"
    tmux select-window -t "=$SESH_CUR:$idx"
  else
    tmux run-shell "sesh connect \"$sel\""
  fi
}

main "$@"
