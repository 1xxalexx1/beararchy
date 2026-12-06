# Beararchy's fish layer. Sourced by the conf.d drop-in
# (config/fish/conf.d/omarchy.fish, installed to ~/.config/fish/conf.d by
# omarchy-setup-beararchy-fish), which sets OMARCHY_PATH before calling this.
# The bash equivalent is default/bash/rc; scripts stay bash.

source $OMARCHY_PATH/default/fish/envs.fish

for f in $OMARCHY_PATH/default/fish/functions/*.fish
  source $f
end

# Aliases and tool integrations are interactive-only, like the bash layer's
# `[[ $- == *i* ]]` guards around them.
if status is-interactive
  source $OMARCHY_PATH/default/fish/aliases.fish
  source $OMARCHY_PATH/default/fish/init.fish
end

# Completions are loaded lazily by fish, one file per command from the
# completions/ dir, so they are not sourced here. Appended, so the user's own
# completions keep priority.
set -p fish_complete_path $OMARCHY_PATH/default/fish
