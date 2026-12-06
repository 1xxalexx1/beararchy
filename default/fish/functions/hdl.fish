# Create a Herdr Dev Layout with editor, ai, and terminal
# (port of default/bash/fns/herdr)
#
# Thin wrapper: the bash implementation stays the single source of truth. The
# herdr pane commands are built with bash's printf %q shell-quoting, which
# fish cannot reproduce, so the bash function is called through bash.
# Usage: hdl <c|cx|codex|other_ai> [<second_ai>]

function hdl --description 'Create a Herdr Dev Layout with editor, ai, and terminal'
  bash -c 'source "$OMARCHY_PATH/default/bash/fns/herdr"; hdl "$@"' _ $argv
end
