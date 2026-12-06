# Create a multi-pane swarm layout with the same command started in each pane (great for AI)
# (port of default/bash/fns/tmux; thin bash wrapper, see tdl.fish)
# Usage: tsl <pane_count> <command>

function tsl --description 'Create a multi-pane swarm layout in tmux'
  bash -c 'source "$OMARCHY_PATH/default/bash/fns/tmux"; tsl "$@"' _ $argv
end
