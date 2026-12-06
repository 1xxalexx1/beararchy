# Spec: bearconfig, declarative machine setup

## Goal
One TOML file describes a Beararchy machine. `bearconfig apply <file>` makes the machine match it. `bearconfig capture <file>` writes the current machine to such a file. Profiles ("dev machine" setups, later a server variant) are just `.toml` files that people copy or extend with `include`.

## Command surface (new command, not an `omarchy-*` script)
- `bin/bearconfig` (mode 755). Python 3, `#!/usr/bin/python3` (precedent: `bin/omarchy-network-wifi`), standard library only; TOML is read with `tomllib`, written with a small hand-rolled emitter (no new dependencies). Must carry the `# omarchy:summary=` line the CLI lint requires.
- `bearconfig apply <file> [--dry-run] [--yes] [--only SECTION[,SECTION]] [--allow-hooks]`
  - Always prints the plan first (what would change, per section). `--dry-run` stops there. Without `--yes` it asks once before applying. Exit 0 if applied or nothing to do, 1 on any failed step (it still runs the other steps and lists failures at the end), 2 on a bad file.
  - Idempotent: a second run prints "nothing to do" and changes nothing.
- `bearconfig capture <file> [--sections a,b] [--dotfiles PATH ...]`
  - Writes `<file>` and, when dotfiles are captured, a sibling directory `<file-stem>.files/` holding copies. Refuses to overwrite an existing file unless `--force`.
- `bearconfig check <file>`: validate schema and print the plan-free summary; exit 2 on errors. (Used by tests and CI.)
- `bearconfig --help` and per-command help. Short, concrete.

## File format (version 1)
```toml
version = 1
name = "my-machine"            # label only
include = ["profiles/web.toml"] # optional; relative to this file; later files override earlier; lists are unioned, tables merged, cycles rejected

[packages]
native = ["fd", "ripgrep"]      # pacman repos
aur = ["zen-browser-bin"]       # via omarchy-pkg-aur-add
remove = ["pinta"]              # ONLY these are ever removed; nothing is removed because it is absent from the file

[defaults]                      # each key maps to the existing omarchy-default-* / xdg helper
browser = "zen"
editor = "zed"
terminal = "foot"
shell = "fish"                  # login shell, via the same sudo -n chsh logic as bin/omarchy-setup-beararchy-fish

[theme]
name = "gruvbox"                # omarchy-theme-set

[system]
timezone = "Europe/Bratislava"
locale = "en_US.UTF-8"
keyboard = "us"                 # reuse existing omarchy helpers if present; else report "unsupported here" and continue

[services]
enable = ["docker.service", "tailscaled.service"]   # system units
disable = ["cups.service"]
user_enable = ["foo.service"]                        # systemctl --user

[tools]                         # installed through the existing helpers used by bin/omarchy-setup-beararchy
install = ["claude", "vibe", "hermes", "ollama", "zed", "zen", "herdr-app"]

[git]
name = "Your Name"
email = "you@example.com"       # only these two keys; nothing credential-like

[dotfiles]                      # destination -> source inside <file-stem>.files/ (or an absolute path)
"~/.config/nvim" = { source = "nvim", mode = "copy" }     # mode: copy (default) or link
"~/.config/fish/conf.d/mine.fish" = { source = "mine.fish" }

[hooks]                         # arbitrary commands; ONLY run with --allow-hooks, shown in the plan either way
post = ["echo done"]
```
Unknown top-level keys are an error (typos must not pass silently). Every section is optional.

## Safety rules (these are acceptance criteria)
1. `apply` never removes a package that is not named in `[packages].remove`, never deletes a file it did not write, and backs up any existing dotfile destination to `<dest>.bearconfig-backup.<timestamp>` before replacing it.
2. `capture` never includes secrets. Dotfile capture is opt-in per path (`--dotfiles`), refuses (with a message) any path under `~/.ssh`, `~/.gnupg`, `~/.aws`, `~/.config/gh`, `~/.config/1Password`, browser profiles, or any file whose name or content matches token/key patterns (reuse the patterns in the sanitizer tests of this repo's sibling project as a reference: `sk-`, `ghp_`, `github_pat_`, `xox`, `AKIA`, `AIza`, `-----BEGIN ... PRIVATE KEY`, `password=`, `token=`); skipped files are listed in the output. `[git]` captures only `user.name` and `user.email`.
3. `apply` refuses to run a section that needs sudo when sudo is not usable non-interactively, unless stdin is a terminal; it reports the skipped section and continues.
4. Hooks never run without `--allow-hooks`.
5. `--dry-run` must have zero side effects (no files written, no commands except read-only queries).
6. File paths: `~` expands to the invoking user's home; `..` escapes out of the `.files` directory are rejected.

## Implementation notes
- Structure the code as small section handlers (`packages`, `defaults`, `theme`, `system`, `services`, `tools`, `git`, `dotfiles`, `hooks`), each with `plan(config, state_reader) -> list[Action]` and `apply(action)`. All command execution goes through one `run()` function so tests can replace it with a recorder. All reads of machine state go through one `State` object (with a real implementation and a fake one for tests).
- Reuse the repo's helpers instead of re-implementing: `omarchy-pkg-add`, `omarchy-pkg-aur-add`, `omarchy-pkg-present`, `omarchy-default-browser`, `omarchy-default-editor`, `omarchy-default-terminal`, `omarchy-theme-set`, `omarchy-install-*`, `bin/omarchy-setup-beararchy-fish`. Read how each is called in `bin/omarchy-setup-beararchy` and mirror it. If a helper does not exist for a key, report that key as unsupported at plan time instead of guessing a command.
- Capture sources: explicit packages from `pacman -Qqen` (native) and `pacman -Qqem` (foreign/AUR); defaults from the omarchy-default-* readers and `xdg-settings`; theme from the current-theme helper; services from `systemctl list-unit-files --state=enabled` (filter out units owned by base packages is NOT required, but exclude units that are `static`/`indirect`); timezone from `timedatectl`; git from `git config --global`.
- Python 3.11+ for `tomllib`; if run on older Python, exit 2 with a clear message.
- Put the schema in `docs/bearconfig.md` (the example above, a field table, the safety rules, how `include` merges, how to write and share a profile) and add `profiles/example.toml` (a small commented example) plus `docs/bearconfig.md` mention that profiles live in `profiles/`.

## Acceptance checks (run all, put real output in specs/bearconfig/RESULT.md)
1. Unit tests in `test/bearconfig/` (python `unittest`, runnable with `python3 -m unittest discover test/bearconfig`), no real system access: parser and schema errors (unknown key, wrong type, missing include, include cycle, `..` in dotfile source), include merge semantics, plan generation per section against a fake `State`, idempotence (second plan is empty), dry-run has no side effects (recorder shows only read-only queries), `remove` is the only removal path, hooks gated, dotfile backup, secret denylist (each pattern and each forbidden directory), capture-then-plan round trip on the fake state yields an empty plan.
2. `bash -n` is not applicable; run `python3 -m py_compile bin/bearconfig` and `python3 -m unittest discover test/bearconfig`; both must pass.
3. A scratch-HOME end-to-end: `HOME=$(mktemp -d) python3 bin/bearconfig capture "$HOME/t.toml" --sections defaults,git` runs without error on this machine (missing helpers produce "unsupported", not a crash), and `bearconfig check` accepts the output.
4. `bearconfig --help`, `bearconfig apply --help`, `bearconfig capture --help` print and exit 0.
5. `git diff --check` clean.

## Out of scope
Hyprland keybinding editing as a first-class section (use `[dotfiles]`), a GUI, remote/URL includes, encrypted values, any change to existing `omarchy-*` scripts, the ISO repo, the `bear` repo.
