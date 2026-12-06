# bearconfig: implementation result

Implemented from `specs/bearconfig/spec.md` on branch `bearconfig`.
`bin/bearconfig` (Python 3.11+, standard library only, `# omarchy:summary=`
metadata line present) provides `apply`, `capture`, and `check`; unit tests
live in `test/bearconfig/`; docs in `docs/bearconfig.md`; a commented profile
in `profiles/example.toml` with its dotfile source in
`profiles/example.files/`.

Commits on the branch (in order): config core (loader, schema, includes,
emitter, `check`), State reader layer + packages/defaults/theme/system plans,
services/tools/git/dotfiles/hooks plans, `apply` (plan-first flow, sudo gate,
hook gate, failure listing), `capture` (secret denylist), docs + example
profile, example dotfile source, this file.

## Acceptance checks, real output

### 1. Unit tests in `test/bearconfig/`

Run: `python3 -m unittest discover test/bearconfig` (Python 3.13.5 on this
machine).

```
Ran 105 tests in 0.345s

OK
```

Coverage, per the spec's list: parser and schema errors (unknown top-level
key, unknown section key, unknown tool, wrong types, bad/missing version,
dotfile `..` source, dest not starting with `~` or `/`, bad mode, package
enable/remove conflicts, service enable/disable conflicts), include merge
semantics (override, union+dedup, deep table merge, later-includes-win,
missing include, cycles, fragment version/name isolation, type conflicts,
duplicate dotfile dest), plan generation per section against a fake State,
idempotence (second plan empty), `--dry-run` records only read-only queries
and writes nothing, `remove` is the only removal path (an installed package
absent from the file is never removed), hooks planned but gated, dotfile
backup (old content preserved in `<dest>.bearconfig-backup.<timestamp>`),
secret denylist (each of the nine patterns, secret filenames, each forbidden
directory, a path deep inside a forbidden tree, one secret file inside an
otherwise clean directory), capture-then-plan round trip on the fake state
(empty plan), capture refuses overwrite without `--force`, `hooks` cannot be
captured, unsupported readers produce notes instead of crashes.

### 2. Compile and test suite

```
$ python3 -m py_compile bin/bearconfig
(no output, rc=0)

$ python3 -m unittest discover test/bearconfig
Ran 105 tests in 0.345s
OK
```

### 3. Scratch-HOME end-to-end

Run on this machine (hostname `brloh`, NOT an Omarchy box: no `pacman`, no
`omarchy-*` helpers on PATH):

```
$ HOME=$(mktemp -d) python3 bin/bearconfig capture "$HOME/t.toml" --sections defaults,git
Wrote /tmp/tmp.dReYfxMS22/t.toml
defaults: unsupported here (browser reader not found)
defaults: unsupported here (editor reader not found)
defaults: unsupported here (terminal reader not found)
(capture rc=0)

$ HOME=$(mktemp -d) python3 bin/bearconfig check "$HOME/t.toml"   # same scratch home
brloh (version 1)
  defaults: shell=fish
ok
(check rc=0)

# t.toml contents:
# Captured by bearconfig capture on 2026-12-06
version = 1
name = "brloh"

[defaults]
shell = "fish"
```

Missing helpers produced "unsupported" notes, not a crash, as required.

### 4. Help

```
$ ./bin/bearconfig --help            -> rc=0, usage: bearconfig [-h] {check,apply,capture} ...
$ ./bin/bearconfig apply --help       -> rc=0, usage: bearconfig apply [-h] [--dry-run] [--yes] [--only SECTION[,SECTION]] ...
$ ./bin/bearconfig capture --help     -> rc=0, usage: bearconfig capture [-h] [--sections A,B] [--dotfiles PATH [PATH ...]] ...
```

### 5. `git diff --check`

```
$ git diff --check
(no output, rc=0; working tree clean)
```

### Bonus smoke (not required by the spec)

`./bin/bearconfig apply profiles/example.toml --dry-run` prints a plan in
which every omarchy-dependent section reports "unsupported here" (helpers
absent on this box), the git section plans real changes read from the global
git config, and the dotfiles section plans the example copy. `rc=0`, no
side effects.

## Spec vs. code: choices made where the spec was open

- **locale**: the existing helpers (`omarchy-language`,
  `omarchy-region-formats`) take a registry code (`en`, `en-DK`), not a
  locale string. bearconfig reverse-looks the configured locale up in the
  two registries those helpers read (`$OMARCHY_PATH/default/i18n/locales.json`,
  `regions.json`) and calls the matching helper with the exact code; a locale
  no registry knows is reported `unsupported here`, never guessed.
- **timezone**: `omarchy-menu-timezone` is an interactive gum menu, so apply
  runs the same command the menu itself runs
  (`sudo timedatectl set-timezone`), and capture reads
  `timedatectl show -p Timezone --value`.
- **keyboard**: the only helper, `omarchy-setup-keyboard`, is an interactive
  menu; per the spec, the key is reported `unsupported here` and skipped.
- **shell**: only `fish` has a setup helper (`omarchy-setup-beararchy-fish`,
  which carries the sudo -n chsh logic); any other shell value is reported
  `unsupported here`.
- **Sudo-skipped actions do not set exit 1**: the spec defines exit 1 as "any
  failed step"; a sudo-gated skip is reported in the output
  (`skipped (sudo not usable non-interactively): ...`) and the run exits 0 if
  nothing failed. Documented in `docs/bearconfig.md`.
- **Unknown keys inside sections are errors too**: the spec mandates this
  only for top-level keys; section keys are validated the same way so
  `[pakages]`-style typos fail `check` everywhere.
- **`version` is required in the file given to apply/check/capture, but may
  be omitted in include fragments**; a fragment's `name`/`version` never
  leak into the merged document.
- **Captured dotfile sources mirror `$HOME`**: `--dotfiles ~/.config/nvim`
  stores the tree under `<file-stem>.files/.config/nvim` and writes
  `"~/.config/nvim" = { source = ".config/nvim" }`, so the source path is
  collision-free; paths outside `$HOME` fall back to their basename.
- **Tools are a closed set** (the seven names, mirroring
  `bin/omarchy-setup-beararchy`); an unknown tool name is a schema error at
  `check` time, since no installer exists for it.

## Not verified here

- **Omarchy-box behavior**: this machine has no `pacman` and no `omarchy-*`
  helpers, so every path that calls those helpers was exercised only through
  the unit tests' recording runner and fake State, and the live e2e above
  exercised the "unsupported" branches. `./test/cli` and `./test/shell`
  (and `./test/all`) were NOT run; they need an Omarchy machine per
  `AGENTS.md`. The `omarchy commands` router will pick up `bin/bearconfig`
  as a hidden command with a summary line; that this passes the CLI lint is
  unverified on this box.
- **Python < 3.11 guard**: only Python 3.13.5 is installed here, so the
  "needs Python 3.11+ (tomllib)" exit-2 path was not executed; it is a
  three-line guard at the top of the script.
- **Real installs/removals/services changes**: nothing was installed,
  removed, enabled, or disabled on any machine; `apply` was only ever run
  with `--dry-run` against real state, per the task rules.
