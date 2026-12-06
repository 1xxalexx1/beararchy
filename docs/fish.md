# fish

Beararchy's interactive shell is fish. Scripts stay bash: every `bin/omarchy-*`
script keeps `#!/bin/bash`, and the bash layer in `default/bash/` is unchanged,
so switching back to bash still gives you the full Omarchy setup.

## What is ported

- `default/fish/envs.fish`: EDITOR, BROWSER, BAT_THEME, man pager, PATH, locale fallback and the Herdr Wayland inheritance, from `default/bash/envs`.
- `default/fish/aliases.fish`: every alias and helper from `default/bash/aliases`. Same names. Aliases with logic (`eff`, `sff`, `open`, `n`, the zoxide `cd` wrapper) are fish functions.
- `default/fish/functions/`: the helpers from `default/bash/fns/` (compression, drives, herdr, rsyncing, ssh helpers, tmux, worktrees).
- `default/fish/init.fish`: starship, mise, zoxide, fzf key bindings and atuin, each loaded only if installed.
- `default/fish/completions/`: completions for the `omarchy` dispatcher.

Aliases and tool integrations load in interactive shells only, like the bash layer.

## How it loads

`config/fish/conf.d/omarchy.fish` is installed to `~/.config/fish/conf.d/omarchy.fish`
by `omarchy-setup-beararchy-fish`. fish loads `conf.d` automatically, so your own
`config.fish` is never edited. Put your overrides in `~/.config/fish/config.fish`
or a later-sorting `conf.d` file.

## Login shell

The setup script runs `chsh` to fish only when fish is installed, listed in
`/etc/shells` and not already your login shell. If that step fails it says so and
the rest of the setup carries on.

## Back to bash

`chsh -s /bin/bash`, then log out and in. Delete
`~/.config/fish/conf.d/omarchy.fish` if you also want fish itself to stop loading it.

## Not ported

The startup-time workarounds in `default/bash/init` (they exist for bash's slow
prompt hooks) have no fish equivalent. bash-only inputrc bindings are replaced by
fish's own key bindings plus fzf's.
