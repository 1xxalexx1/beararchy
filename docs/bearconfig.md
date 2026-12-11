# bearconfig

One TOML file describes a Beararchy machine. `bearconfig apply <file>` makes
the machine match it, `bearconfig capture <file>` writes the machine to one. A
profile is just such a file: copy it, extend it with `include`, and share it.

    bearconfig check machine.toml           # validate and summarize
    bearconfig apply machine.toml --dry-run # print the plan, change nothing
    bearconfig apply machine.toml --yes     # apply without asking
    bearconfig capture my-machine.toml      # write the machine to a file
    bearconfig profiles                     # list shipped and user profiles
    bearconfig check profile:dev            # a profile by name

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
description = "Office laptop" # optional; `bearconfig profiles` prints it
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

[models]                        # local models, set up with omarchy models use
use = ["best:text", "qwen3.8-27b-gufo"] # best:<kind> (text, image, video,
                                # music) or an exact recipe name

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
| `packages` | `native`, `aur`, `remove` | lists of package names | `pacman` backend: `omarchy-pkg-add`, `omarchy-pkg-aur-add`, `omarchy-pkg-drop`; `apt` backend: `apt-get install -y --no-install-recommends` / `apt-get remove -y` via `profiles/package-map.toml` |
| `defaults` | `browser`, `editor`, `terminal` | string, one of the helper's choices | `omarchy-default-browser`, `omarchy-default-editor`, `omarchy-default-terminal` |
| `defaults` | `shell` | string; only `fish` is supported | `omarchy-setup-beararchy-fish` (same sudo -n chsh logic) |
| `theme` | `name` | string, a theme folder (or its display form) | `omarchy-theme-set` |
| `system` | `timezone` | string, a zoneinfo name | `sudo timedatectl set-timezone` |
| `system` | `locale` | string, a locale the registries know | `omarchy-language` or `omarchy-region-formats` |
| `system` | `keyboard` | string | unsupported: no non-interactive helper exists |
| `services` | `enable`, `disable` | lists of system units | `sudo systemctl enable` / `disable` |
| `services` | `user_enable` | list of user units | `systemctl --user enable` |
| `tools` | `install` | list of: claude, vibe, hermes, ollama, zed, zen, herdr-app | the same installers `omarchy-setup-beararchy` calls |
| `models` | `use` | list of `best:<kind>` (text, image, video, music) or recipe names | `omarchy models use <recipe> --detach`, only under `--yes` |
| `remote` | `mode`, `sudo` | `mode`: `tailscale` or `off`; `sudo`: `no` or `limited`. Never a key | `omarchy-setup-remote-agent` / `omarchy-remote-agent-remove` (see `docs/remote-agent.md`) |
| `git` | `name`, `email` | strings | `git config --global` |
| `dotfiles` | `<dest>` = `{ source, mode }` | `source` inside `<file-stem>.files/` (or an absolute path); `mode` `copy` (default) or `link` | file copy or symlink, with backup |
| `hooks` | `post` | list of shell commands | `bash -c`, only under `--allow-hooks` |

## Includes

`include` lists files relative to the file that names them, or a named
profile in the `profile:<name>` form (resolved like everywhere else: the
user's directory first, then the shipped one). They are fragments: they may
omit `version` and do not need a `name`. Merge rules:

- Files merge in order: an earlier include is the base, a later include (and
  then the including file itself) overrides it.
- Lists are unioned without duplicates; tables are merged key by key.
- `version`, `name` and `description` come only from the file being loaded.
- A missing include, an include cycle, the same dotfile destination in two
  files, or a list-vs-scalar conflict between files is an error.

## Models

`[models]` makes the local models part of the file: `use` lists what should
be set up, each entry either `best:<kind>` (kind one of text, image, video or
music: whatever the engine recommends for this machine) or an exact recipe
name, as `omarchy models list` prints them.

- Planning reads `omarchy models status --json` and `list --json`: an entry
  already set up is a no-op, and apply never removes weights. Removal is out
  of scope; `omarchy models remove <recipe>` stays a manual command.
- Setting a model up runs `omarchy models use <recipe> --detach`. It
  downloads weights, so it only runs under `--yes`, and the plan lists the
  download size when the catalog provides one.
- An unknown recipe, one that does not fit this machine, or a `best:<kind>`
  with no best recipe is reported as a failed step (exit 1), never silently
  skipped.
- `capture` records the recipes that are set up by their exact names, never
  `best:`, and notes when `omarchy-models` is missing.

`omarchy models fit` prints the catalog as a table -- which recipes fit, the
best of each kind -- for picking a name by hand.

## Profiles

A profile is a config file with a name instead of a path. `profile:<name>`
resolves to `~/.config/beararchy/profiles/<name>.toml` first, then to the
shipped `$OMARCHY_PATH/profiles/<name>.toml`, so a file of your own shadows a
shipped one with the same name. `bearconfig profiles` lists both groups with
their `description` keys; an unknown name exits 2 and lists what exists.

    bearconfig profiles                  # what ships, what you have
    bearconfig check profile:dev         # validate without touching anything
    bearconfig apply profile:dev --dry-run
    bearconfig apply profile:server --yes

The same `profile:<name>` form works inside `include`, which is how the
shipped profiles build on each other, and from any file: keep the profile as
the base and put the machine's own deltas in the top file.

```toml
version = 1
name = "tower"
include = ["profile:dev"]

[packages]
native = ["bottom"]   # added on top of the profile's list
```

### Shipped profiles

| Profile | What it is |
|---|---|
| `base` | fish plus git, ripgrep, fd, bat, eza, zoxide, fzf, btop; no desktop choices |
| `dev` | base plus docker (with buildx and compose), lazygit, mise, nvim, uv; installs nothing proprietary (`[tools]` stays empty) |
| `local-ai` | base plus the best local text model for this machine (`best:text` picks it per machine) |
| `minimal` | base and nothing else; its comments document building your own profile |
| `server` | a headless Arch target: sshd, ufw, fail2ban, timesyncd, tmux; no desktop/theme/defaults sections |
| `example` | a commented tour of every section; copy it or include it |

### Writing your own

Put `myname.toml` in `~/.config/beararchy/profiles/` and it becomes
`profile:myname` everywhere: apply, check, and other profiles' `include`. The
optional top-level `description` key is what `bearconfig profiles` prints.
`version = 1` is required in any file you run directly; an include fragment
may omit it.

`bearconfig capture` writes a standalone file (no `include`), so a captured
machine can be diffed, committed, and turned into a profile by deleting what
you do not want to manage.

### How the server profile differs

`server` targets a headless Arch install: on top of base it declares only
`[packages]` (openssh, ufw, fail2ban, tmux, htop, rsync) and `[services]`
(`sshd.service`, `ufw.service`, `systemd-timesyncd.service`) -- nothing that
needs a running desktop. Desktop sections are safe everywhere, though: with
no Hyprland session, `theme` and the browser/editor/terminal `defaults` are
reported `unsupported here` and skipped instead of running helpers that
would fail there, so the plan and the exit code stay clean.

### Debian / Ubuntu (`apt` backend)

`[packages]` runs behind a package-backend abstraction with two backends:
`pacman` (Arch / Omarchy, unchanged) and `apt` (Debian / Ubuntu). The backend
is chosen automatically from `/etc/os-release` (`ID` and `ID_LIKE`), or forced
with `--backend pacman` / `--backend apt`:

    bearconfig check profile:server
    bearconfig apply profile:server --dry-run
    bearconfig apply profile:server --backend apt --dry-run
    bearconfig apply profile:server --yes

How the `apt` backend works:

- **Installed state**: `dpkg-query -W -f='${Status}\n' <pkg>` (a package counts
  as installed only when its status is `install ok installed`; removed packages
  with leftover config files do not count as installed).
- **Apply**: `apt-get install -y --no-install-recommends <pkg>` (and
  `apt-get remove -y <pkg>` for entries explicitly listed under
  `[packages].remove`) with `DEBIAN_FRONTEND=noninteractive`. Commands run with
  `sudo` for non-root users and directly when running as root (`uid 0`).
- **Package mapping**: canonical (Arch) package names in profiles map to apt
  names through `profiles/package-map.toml` under `[apt]`:
  - `fd = "fd-find"` installs/checks `fd-find` when a profile asks for `fd`.
  - `mise-bin = { skip = "..." }` skips the package on `apt` and prints the
    reason in the plan.
  - Any name missing from `profiles/package-map.toml` is reported as
    `unsupported here` rather than guessed. `[packages].aur` entries are never
    installed on `apt` (they are skipped with their map reason, or reported as
    unsupported).
- **Capture**: `bearconfig capture --backend apt` reads `apt-mark showmanual`
  and reverse-maps known apt names back to their canonical Arch names.
- **Other sections**: `services` (`systemctl`), `defaults.shell`, `git`,
  `dotfiles`, and `hooks` stay as they are; desktop sections (`theme` and
  browser/editor/terminal `defaults`) report `unsupported here` when no
  Hyprland session is running. Missing helpers (`systemctl`,
  `omarchy-setup-beararchy-fish`) are reported `unsupported here` rather than
  failing the run, so `profile:server` checks and applies cleanly on Debian 13.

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
5. A model setup only runs under `--yes` (it downloads weights over the
   network); it is shown in the plan either way, and apply never removes a
   model's weights.
6. `--dry-run` has zero side effects: no files written, no commands beyond
   read-only queries.
7. File paths: `~` expands to the invoking user's home; `..` escapes out of
   the `.files` directory are rejected at `check` time.

## Exit codes

`apply`: 0 applied or nothing to do, 1 any failed step (the other steps still
run and every failure is listed), 2 bad file or bad arguments. `capture`: 0
written, 1 refused to overwrite (use `--force`), 2 bad arguments. `check`: 0
ok, 2 errors. `profiles`: 0 always (an unreadable profile file is skipped,
not an error). A `profile:<name>` that does not exist is an error: exit 2
with the available names listed.

## Tests

`python3 -m unittest discover test/bearconfig` runs the suite with no real
system access: machine state is faked and every command is recorded.
