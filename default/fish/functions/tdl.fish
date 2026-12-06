# Create a Tmux Dev Layout with editor, ai, and terminal
# (port of default/bash/fns/tmux)
#
# Thin wrapper: the bash implementation stays the single source of truth. The
# tmux send-keys commands are built with bash's printf %q shell-quoting, which
# fish cannot reproduce, so the bash function is called through bash.
# Usage: tdl <c|cx|codex|other_ai> [<second_ai>]

function tdl --description 'Create a Tmux Dev Layout with editor, ai, and terminal'
  bash -c 'source "$OMARCHY_PATH/default/bash/fns/tmux"; tdl "$@"' _ $argv
end
