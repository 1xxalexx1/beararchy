# profiles spec: implementation result

Implemented from `specs/profiles/spec.md` on branch `profiles` (worktree
branch only; nothing pushed, no remotes touched). `bearconfig` gains a
`profiles` command, `profile:<name>` resolution for `apply`/`check` and for
`include`, an optional `description` schema key, four shipped profiles
(`base`, `dev`, `minimal`, `server`), Hyprland-session gating for the
desktop sections, and the docs the spec asks for (including the
not-implemented Debian port note).

Commits on the branch (in order): `description` schema key; `profile:`
resolution + `profiles` command; desktop-section Hyprland gating; shipped
profiles; docs; this file.

## Acceptance checks, real output

Run on `brloh` (Python 3.13.5), NOT an Omarchy box: no `pacman`, no
`omarchy-*` helpers on PATH, no Hyprland session. `$OMARCHY_PATH` was set to
the checkout for the live runs, as the dev channel does.

### 1. Unit tests

```
$ python3 -m unittest discover test/bearconfig
Ran 124 tests in 0.656s

OK
```

New tests (in `test/bearconfig/test_profiles.py`, plus additions to
`test_config.py`, `test_plan.py`, `test_apply.py`, `test_capture.py`):
user dir wins over shipped (top level and inside includes), unknown name
exits 2 listing available names, bad profile names rejected, `profile:`
includes resolve and cycle like path includes, plain paths still work,
`profiles` listing (shipped + user, descriptions, unreadable files skipped,
empty groups), and every shipped profile (glob of `profiles/*.toml`) passes
`check` with a non-empty `description`. The headless behavior is tested at
plan level (theme and browser/editor/terminal defaults become notes) and
end-to-end (`apply --dry-run` exits 0, no desktop helper called).

### 2. Every shipped profile passes check

```
$ for p in base dev minimal server example; do bearconfig check profile:$p; done
base (version 1)
  packages: 8 native, 0 aur, 0 remove
  defaults: shell=fish
ok
dev (version 1)
  packages: 15 native, 0 aur, 0 remove
  defaults: shell=fish
ok
minimal (version 1)
  packages: 8 native, 0 aur, 0 remove
  defaults: shell=fish
ok
server (version 1)
  packages: 14 native, 0 aur, 0 remove
  defaults: shell=fish
  services: 3 enable, 0 disable, 0 user
ok
example (version 1)
  ... (all sections)
ok
(each rc=0)
```

### 3. `bearconfig profiles` (real output, abbreviated paths)

```
$ OMARCHY_PATH=$PWD ./bin/bearconfig profiles
Shipped profiles (/…/profiles/profiles):
  base     Every machine's starting point: fish plus git, ripgrep, fd, bat, eza, zoxide, fzf, btop
  dev      Base plus docker, lazygit, mise, nvim and uv for everyday development
  example  A commented tour of every section; copy it, edit it, or include it
  minimal  Base only; an empty drawer to build your own profile from
  server   Headless Arch target: sshd, ufw, fail2ban, timesyncd, tmux; no desktop sections
User profiles (/home/alex/.config/beararchy/profiles):
  (none)
rc=0
```

### 4. Unknown profile name

```
$ ./bin/bearconfig check profile:nope
error: no profile named 'nope' (available: base, dev, example, minimal, server)
rc=2
```

### 5. `--help` for each command

```
bearconfig --help          -> rc=0
bearconfig apply --help    -> rc=0
bearconfig capture --help  -> rc=0
bearconfig check --help    -> rc=0
bearconfig profiles --help -> rc=0
```

### 6. Compile and whitespace

```
$ python3 -m py_compile bin/bearconfig
rc=0
$ git diff --check 345796ab7..HEAD
(no output; clean)
$ git status
clean (after this file is committed)
```

### 7. Scratch-HOME shadowing and server dry run (bonus smoke)

```
$ scratch=$(mktemp -d); …base.toml written into $scratch/.config/beararchy/profiles…
$ HOME=$scratch ./bin/bearconfig check profile:base
my-base (version 1)
  packages: 1 native, 0 aur, 0 remove
ok
$ HOME=$scratch ./bin/bearconfig profiles | tail -2
User profiles (/tmp/tmp.*/.config/beararchy/profiles):
  base  Mine, shadowing the shipped base

$ ./bin/bearconfig apply profile:server --dry-run
Plan for server (from /…/profiles/profiles/server.toml):

packages:
  unsupported here: omarchy-pkg-present not found
defaults:
  unsupported here: omarchy-setup-beararchy-fish not found
services:
  enable ufw.service

rc=0
```

The dry run shows the box's real state read through read-only queries only:
helpers missing here, `systemd-timesyncd`/`sshd` already enabled on this
machine (so only `ufw.service` planned), nothing written.

## Spec vs. code: choices made where the spec was open

- **`example.toml` gained one line.** The spec says both "keep
  `profiles/example.toml` as is" and "every shipped profile ... has a
  description". Reconciled by adding only the `description` line the listing
  reads; every other byte of the file is unchanged. If the maintainer
  disagrees, delete the line and drop `example` from the description test.
- **Shipped dir when `$OMARCHY_PATH` is unset.** The spec names
  `$OMARCHY_PATH/profiles` for resolution but not the fallback. Resolution
  uses `$OMARCHY_PATH/profiles` when the variable is set, then falls back to
  the checkout the script lives in (`bin/../profiles`), then
  `/usr/share/omarchy/profiles` (the pattern `locale_registry` already uses).
  On a dev-channel box `$OMARCHY_PATH` is always set, so the fallbacks only
  matter when running straight from a checkout.
- **User shadowing is global, including inside includes.** `profile:base`
  resolves user-first everywhere, so a user's `base.toml` also backs
  `include = ["profile:base"]` inside a shipped profile. Documented in
  `docs/bearconfig.md`.
- **Profile names are constrained** to `[A-Za-z0-9][A-Za-z0-9._-]*`
  (no slashes, no `..`); anything else is an "invalid profile name" error,
  exit 2, before any filesystem lookup.
- **`description` behaves like `name`**: validated as a non-empty string,
  never inherited from an include fragment, only read by the listing.
- **"Unsupported here" scope.** The theme handler (omarchy-theme-set drives a
  live session: `hyprctl` reload, animations) and the browser/editor/terminal
  defaults (their helpers end by notifying the desktop) are gated on a
  Hyprland session (`HYPRLAND_INSTANCE_SIGNATURE`, else `pgrep -x Hyprland`).
  With no session they are notes, not planned actions, so a headless apply
  exits 0. `system.locale` was left ungated on purpose: setting a locale is
  meaningful headless, even though `omarchy-language`'s notification tail
  can exit non-zero on a session-less box; the real work still applies and
  the failure is listed (exit 1). Noted here as a known wart, out of the
  spec's desktop-section scope.
- **`profiles` listing skips files that do not parse** (they cannot be
  applied anyway; `check` on them errors properly) and prints
  `(no description)` when the key is absent.

## Not verified here

- **Omarchy-box behavior.** This machine has no `pacman`, no `omarchy-*`
  helpers and no Hyprland session, so every helper path was exercised only
  through the unit tests' recording runner and fake State, and the live runs
  above exercised the "unsupported" branches. `./test/cli`, `./test/shell`
  and `./test/all` were NOT run; they need an Omarchy machine per
  `AGENTS.md`.
- **The `omarchy` router's `omarchy:args` line** now includes `profiles`
  (and the examples line mentions `bearconfig profiles`); that the router
  lints and lists it correctly is unverified on this box, same caveat as the
  bearconfig RESULT.
- **Real installs/services.** Nothing was installed, removed or enabled on
  any machine; `apply` was only ever run with `--dry-run`.
- **Theme gating against a real Hyprland session** (does `pgrep -x Hyprland`
  hold in every login method) was reasoned from the existing scripts'
  patterns (`omarchy-update-restart` uses the same probe), not measured.
- **A packaged (non-dev-channel) install**: whether `/usr/share/omarchy/profiles`
  is where a package would put the shipped profiles is unverified; the dev
  channel always sets `$OMARCHY_PATH`, so this only affects a hypothetical
  packaged bearconfig.

## Follow-up run: the local-ai spec

The local-ai spec (`specs/local-ai/spec.md`, which builds on the profiles
work: a `[models]` section in `bearconfig`, the `omarchy-models-fit`
table, a `local-ai` profile) was implemented afterwards on the `local-ai`
worktree branch, same rules: worktree branch only, nothing pushed, no
remotes touched. Its acceptance record with the real outputs — 156 unit
tests OK, the new shell test green, `bearconfig check profile:local-ai`
rc=0, `git diff --check` clean, and the not-verified list — lives in
[specs/local-ai/RESULT.md](../local-ai/RESULT.md).
