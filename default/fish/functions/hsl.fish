# Create a multi-pane swarm layout with the same command started in each pane (great for AI)
# (port of default/bash/fns/herdr; thin bash wrapper, see hdl.fish)
# Usage: hsl <pane_count> <command>

function hsl --description 'Create a multi-pane swarm layout in herdr'
  bash -c 'source "$OMARCHY_PATH/default/bash/fns/herdr"; hsl "$@"' _ $argv
end
