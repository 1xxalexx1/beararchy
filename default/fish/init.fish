# Interactive tool integrations, ported from default/bash/init.
#
# Fish needs none of the bash file's startup-time hacks: no PS0 command-title
# hook, no init-output caching, no PS2 pre-rendering, no history shopts — fish
# runs its integrations natively and cheaply. The bash completer (sourced at
# the end of default/bash/init) is replaced by fish completions in
# default/fish/completions.

# Keep the agent-account dispatchers for claude, codex and grok ahead of
# everything else on PATH (mise activate reorders it after this runs).
function _omarchy_prioritize_agent_accounts_path
  set -l dir $HOME/.local/state/omarchy/agent-accounts/bin
  if test (count $PATH) -eq 0; or test "$PATH[1]" != "$dir"
    # Short flags: fish 4.0.2's long --move --prepend combination does not
    # move an existing entry, the short forms do.
    fish_add_path -g -m -P $dir
  end
end

if type -q mise
  mise activate fish | source
  _omarchy_prioritize_agent_accounts_path
end

if status is-interactive; and test "$TERM" != dumb; and type -q starship
  starship init fish | source
end

if type -q zoxide
  zoxide init fish | source
end

# fzf --fish provides the key bindings (Ctrl-R, Ctrl-T, Alt-C) and the
# completion integration; the bash layer deliberately binds keys only, but
# fish has no separate key-bindings-only file to source.
if status is-interactive; and type -q fzf
  fzf --fish | source
end

if type -q atuin
  atuin init fish | source
end

# `try` prints bash init code, so its real command is set up inside bash.
if type -q try
  function try --description 'try (bash-init tool, run through bash)'
    bash -c 'eval "$(SHELL=/bin/bash command try init ~/Work/tries)"; try "$@"' try $argv
  end
end
