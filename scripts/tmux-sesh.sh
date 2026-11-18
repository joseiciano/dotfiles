#!/bin/bash

main() {
  tmux run-shell "sesh connect \"$(
    sesh list --icons | fzf-tmux -p 90%,90% \
      --no-sort --ansi --border-label ' sesh ' --prompt '⚡  ' \
      --header '  j/k move  / search  q quit | ^a all ^t tmux ^g configs ^x zoxide ^d tmux kill ^f find' \
      --no-input \
      --bind 'tab:down,btab:up' \
      --bind 'j:down,k:up,g:first,G:last,q:abort,i:show-input+unbind(j,k,g,G,q,i,/)' \
      --bind '/:show-input+unbind(j,k,g,G,q,i,/)' \
      --bind 'esc:transform:[ "$FZF_INPUT_STATE" = hidden ] && echo abort || echo "hide-input+clear-query+rebind(j,k,g,G,q,i,/)"' \
      --bind 'ctrl-a:change-prompt(⚡  )+reload(sesh list --icons)' \
      --bind 'ctrl-t:change-prompt(🪟  )+reload(sesh list -t --icons)' \
      --bind 'ctrl-g:change-prompt(⚙️  )+reload(sesh list -c --icons)' \
      --bind 'ctrl-x:change-prompt(📁  )+reload(sesh list -z --icons)' \
      --bind 'ctrl-f:change-prompt(🔎  )+reload(fd -H -d 2 -t d -E .Trash . ~)' \
      --bind 'ctrl-d:execute(tmux kill-session -t {2..})+change-prompt(⚡  )+reload(sesh list --icons)' \
      --preview-window 'down:60%,nowrap' \
      --preview '~/dotfiles/scripts/tmux-sesh-preview.sh {2..}'
  )\""
}

main
