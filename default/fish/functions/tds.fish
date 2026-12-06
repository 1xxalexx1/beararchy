# Create a Tmux Dev Square layout with editor, diff watch, terminal, and opencode
# (port of default/bash/fns/tmux; thin bash wrapper, see tdl.fish)
# Usage: tds

function tds --description 'Create a Tmux Dev Square layout with editor, diff watch, terminal, and opencode'
  bash -c 'source "$OMARCHY_PATH/default/bash/fns/tmux"; tds "$@"' _ $argv
end
