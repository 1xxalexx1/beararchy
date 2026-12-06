# Create multiple tdl windows with one per subdirectory in the current directory
# (port of default/bash/fns/tmux; thin bash wrapper, see tdl.fish)
# Usage: tdlm <c|cx|codex|other_ai> [<second_ai>]

function tdlm --description 'Create multiple tdl windows with one per subdirectory'
  bash -c 'source "$OMARCHY_PATH/default/bash/fns/tmux"; tdlm "$@"' _ $argv
end
