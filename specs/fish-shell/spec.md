# Spec: fish as the default interactive shell

## Goal
Beararchy's interactive shell is fish. Everything Omarchy's bash layer gives an interactive user (env, aliases, helper functions, prompt, mise, zoxide, fzf, completions, key bindings) works the same in fish. Scripts stay bash.

## Constraints
- Every `bin/omarchy-*` script keeps `#!/bin/bash`. Do not touch them for this feature. Never change `OMARCHY_PATH`, command names or paths (AGENTS.md section 3).
- Bash must keep working as before for anyone who switches back or runs `bash`. Do not delete or edit `default/bash/*` except where a shared value must move; prefer duplicating small values over refactoring.
- The user may already have `~/.config/fish`. Never edit or overwrite their `config.fish`. Ship Beararchy's fish layer as a drop-in `conf.d` file that fish auto-loads.
- No secrets, no network access in the shell startup path, startup must stay fast (no sync subprocess chains beyond what bash did; use `status is-interactive` guards).

## Layout to create
- `default/fish/rc.fish`: sourced by the conf.d drop-in; sources the pieces below in order, only when interactive where the bash layer is interactive-only.
- `default/fish/envs.fish`: port of `default/bash/envs` (EDITOR, SUDO_EDITOR, BROWSER, BAT_THEME, MANROFFOPT, MANPAGER, PATH additions, locale fallback, HERDR_ENV Wayland inheritance). Use `set -gx`, `fish_add_path`.
- `default/fish/aliases.fish`: port of `default/bash/aliases` as fish `abbr`/`alias`/functions. Aliases with logic (eff, sff, zd/cd wrapper, open, n) become functions. Keep the same names.
- `default/fish/functions/*.fish`: one file per function, ported from every file in `default/bash/fns/` (compression, drives, herdr, rsyncing, ssh-port-forwarding, ssh-reconnect, tmux, worktrees). If a function is deeply bash-specific, make a thin fish wrapper that calls the bash implementation via `bash -c 'source ... ; fn "$@"'` and say so in a comment.
- `default/fish/init.fish`: starship, mise, zoxide, fzf key bindings, atuin if present, each guarded with `type -q`. Fish-native init (`starship init fish`, `mise activate fish`, `zoxide init fish`, `fzf --fish`). Do not port the bash startup-time hacks in `default/bash/init`; note in a comment that fish needs none of them. Keep the agent-accounts PATH prioritisation (`_omarchy_prioritize_agent_accounts_path`) equivalent.
- `default/fish/completions/`: only what `default/bash/completions` provides for omarchy commands (see `bin/omarchy-cmd-complete`); fish-native completions for `omarchy` subcommands if the data source allows, otherwise document the gap.
- `config/fish/conf.d/omarchy.fish`: the drop-in. Content: `set -q OMARCHY_PATH; or set -gx OMARCHY_PATH /usr/share/omarchy` then `source $OMARCHY_PATH/default/fish/rc.fish`.
- `bin/omarchy-setup-beararchy-fish` (mode 755, `# omarchy:summary=` and `# omarchy:hidden=true`): idempotent. Installs the drop-in to `~/.config/fish/conf.d/omarchy.fish` (backup any existing file that differs), and sets the login shell to fish with `chsh -s "$(command -v fish)"` only when fish is installed, listed in /etc/shells, and the current shell is not already fish. Failures print a message and exit 0 for the chsh step (do not break the setup run).
- Call the new script from `bin/omarchy-setup-beararchy` as a new `step "Fish shell" omarchy-setup-beararchy-fish`, and add `fish` to `install/omarchy-base.packages` (alphabetical position).
- New migration `migrations/<timestamp>.sh` (timestamp larger than the newest existing file) that runs `omarchy-setup-beararchy-fish`, with an echo line first and idempotent like the others (follow `agents/skills/migrations.md`).
- `docs/fish.md`: what is ported, what is not, how to go back to bash (`chsh -s /bin/bash`), how to override.

## Acceptance checks (run all, report real output)
1. `fish -n` (syntax check) passes on every `*.fish` file you created.
2. `bash -n` passes on the new script and migration. `git diff --check` is clean.
3. With a scratch HOME (`HOME=$(mktemp -d)`), `OMARCHY_PATH=$PWD`, run `fish --no-config -c 'source default/fish/rc.fish; echo ok'` and then an interactive-ish smoke: `fish --no-config -i -c 'type -q eff; and type -q zd; and echo functions-ok'`. Report what happens when starship/mise/zoxide/fzf are absent (must not error).
4. Every alias and function name defined in `default/bash/aliases` and `default/bash/fns/*` exists in fish (script a comparison and print any missing names).
5. Run `bin/omarchy-setup-beararchy-fish` twice against a scratch HOME with a stub `chsh` on PATH (record calls) and show it is idempotent.

## Out of scope
Changing any terminal emulator config, the Herdr launcher, `xdg-terminal-exec`, any `bin/omarchy-*` script other than the setup script call, section 7 items of AGENTS.md.
