# Create a Herdr Dev Square layout with editor, diff watch, terminal, and opencode
# (port of default/bash/fns/herdr; thin bash wrapper, see hdl.fish)
# Usage: hds

function hds --description 'Create a Herdr Dev Square layout with editor, diff watch, terminal, and opencode'
  bash -c 'source "$OMARCHY_PATH/default/bash/fns/herdr"; hds "$@"' _ $argv
end
