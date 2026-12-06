# bearconfig

One TOML file describes a Beararchy machine. `bearconfig apply <file>` makes
the machine match it, `bearconfig capture <file>` writes the machine to one. A
profile is just such a file: copy it, extend it with `include`, and share it.

    bearconfig check machine.toml           # validate and summarize
    bearconfig apply machine.toml --dry-run # print the plan, change nothing
    bearconfig apply machine.toml --yes     # apply without asking
    bearconfig capture my-machine.toml      # write the machine to a file

The script is `bin/bearconfig` (Python 3.11+, standard library only). It is
not an `omarchy-*` helper: it drives the existing helpers
(`omarchy-pkg-add`, `omarchy-pkg-aur-add`, `omarchy-pkg-drop`,
`omarchy-default-*`, `omarchy-theme-set`, `omarchy-install-*`,
`omarchy-setup-beararchy-fish`) the same way `bin/omarchy-setup-beararchy`
does, and reports any key it has no helper for as `unsupported here` instead
of guessing a command.

## File format (version 1)

```toml
version = 1
name = "my-machine"            # label only
include = ["profiles/web.toml"] # optional; see "Includes" below

[packages]
native = ["fd", "ripgrep"]      # pacman repos
aur = ["zen-browser-bin"]       # via omarchy-pkg-aur-add
remove = ["pinta"]              # ONLY these are ever removed; nothing is
                                # removed because it is absent from the file

[defaults]                      # each key maps to an omarchy-default helper
browser = "zen"
editor = "zed"
terminal = "foot"
shell = "fish"                  # login shell; only fish has a setup helper

[theme]
name = "gruvbox"                # omarchy-theme-set

[system]
timezone = "Europe/Bratislava" # timedatectl, like omarchy-menu-timezone
locale = "en_US.UTF-8"          # omarchy-language / omarchy-region-formats
keyboard = "us"                 # reported "unsupported here": the only omarchy
                                # keyboard helper is an interactive menu

[services]
enable = ["docker.service"]     # systemctl (system units, needs sudo)
disable = ["cups.service"]
user_enable = ["foo.service"]   # systemctl --user

[tools]                         # the installers omarchy-setup-beararchy uses
install = ["claude", "vibe", "hermes", "ollama", "zed", "zen", "herdr-app"]

[git]
name = "Your Name"
email = "you@example.com"       # only these two keys; nothing credential-like

[dotfiles]                      # destination -> source in <file-stem>.files/
"~/.config/nvim" = { source = "nvim", mode = "copy" }     # mode: copy (default) or link
"~/.config/fish/conf.d/mine.fish" = { source = "mine.fish" }

[hooks]                         # arbitrary commands; ONLY run with --allow-hooks
post = ["echo done"]
```

Every section is optional. Unknown keys anywhere are errors, so a typo fails
`check` instead of silently doing nothing. A tool name that is not one of the
seven is an error too.

## Fields

| Section | Key | Type | Applied through |
|---|---|---|---|
| `packages` | `native`, `aur`, `remove` | lists of package names | `omarchy-pkg-add`, `omarchy-pkg-aur-add`, `omarchy-pkg-drop` |
| `defaults` | `browser`, `editor`, `terminal` | string, one of the helper's choices | `omarchy-default-browser`, `omarchy-default-editor`, `omarchy-default-terminal` |
| `defaults` | `shell` | string; only `fish` is supported | `omarchy-setup-beararchy-fish` (same sudo -n chsh logic) |
| `theme` | `name` | string, a theme folder (or its display form) | `omarchy-theme-set` |
| `system` | `timezone` | string, a zoneinfo name | `sudo timedatectl set-timezone` |
| `system` | `locale` | string, a locale the registries know | `omarchy-language` or `omarchy-region-formats` |
| `system` | `keyboard` | string | unsupported: no non-interactive helper exists |
| `services` | `enable`, `disable` | lists of system units | `sudo systemctl enable` / `disable` |
| `services` | `user_enable` | list of user units | `systemctl --user enable` |
| `tools` | `install` | list of: claude, vibe, hermes, ollama, zed, zen, herdr-app | the same installers `omarchy-setup-beararchy` calls |
| `git` | `name`, `email` | strings | `git config --global` |
| `dotfiles` | `<dest>` = `{ source, mode }` | `source` inside `<file-stem>.files/` (or an absolute path); `mode` `copy` (default) or `link` | file copy or symlink, with backup |
| `hooks` | `post` | list of shell commands | `bash -c`, only under `--allow-hooks` |

## Includes

`include` lists files relative to the file that names them. They are fragments:
they may omit `version` and do not need a `name`. Merge rules:

- Files merge in order: an earlier include is the base, a later include (and
  then the including file itself) overrides it.
- Lists are unioned without duplicates; tables are merged key by key.
- `version` and `name` come only from the file being loaded.
- A missing include, an include cycle, the same dotfile destination in two
  files, or a list-vs-scalar conflict between files is an error.

## Profiles

Profiles live in `profiles/` in this repository; `profiles/example.toml` is a
commented starting point. To use one, either copy it and edit, or keep the
profile as an include and put the machine's own deltas in the top file:

```toml
version = 1
name = "tower"
include = ["profiles/example.toml"]

[packages]
native = ["bottom"]   # added on top of the profile's list
```

`bearconfig capture` writes a standalone file (no `include`), so a captured
machine can be diffed, committed, and turned into a profile by deleting what
you do not want to manage.

## Safety rules

1. `apply` never removes a package that is not named in `[packages].remove`,
   never deletes a file it did not write, and backs up any existing dotfile
   destination to `<dest>.bearconfig-backup.<timestamp>` before replacing it.
2. `capture` never includes secrets. Dotfile capture is opt-in per path
   (`--dotfiles`), refuses anything under `~/.ssh`, `~/.gnupg`, `~/.aws`,
   `~/.config/gh`, `~/.config/1Password`, and browser profiles, and skips any
   file whose name or content matches the token/key patterns (`sk-`, `ghp_`,
   `github_pat_`, `xox`, `AKIA`, `AIza`, `-----BEGIN ... PRIVATE KEY`,
   `password=`, `token=`). Skipped files are listed in the output. `[git]`
   captures only `user.name` and `user.email`.
3. `apply` refuses to run an action that needs sudo when sudo is not usable
   non-interactively and stdin is not a terminal; the skipped action is
   reported and the rest still runs.
4. Hooks never run without `--allow-hooks`; they are shown in the plan either
   way.
5. `--dry-run` has zero side effects: no files written, no commands beyond
   read-only queries.
6. File paths: `~` expands to the invoking user's home; `..` escapes out of
   the `.files` directory are rejected at `check` time.

## Exit codes

`apply`: 0 applied or nothing to do, 1 any failed step (the other steps still
run and every failure is listed), 2 bad file or bad arguments. `capture`: 0
written, 1 refused to overwrite (use `--force`), 2 bad arguments. `check`: 0
ok, 2 errors.

## Tests

`python3 -m unittest discover test/bearconfig` runs the suite with no real
system access: machine state is faked and every command is recorded.
