# Create multiple hdl tabs with one per subdirectory in the current directory
# (port of default/bash/fns/herdr; thin bash wrapper, see hdl.fish)
# Usage: hdlm <c|cx|codex|other_ai> [<second_ai>]

function hdlm --description 'Create multiple hdl tabs with one per subdirectory'
  bash -c 'source "$OMARCHY_PATH/default/bash/fns/herdr"; hdlm "$@"' _ $argv
end
