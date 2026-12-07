# local-ai spec: implementation result

Implemented from `specs/local-ai/spec.md` on the `local-ai` worktree branch
(worktree branch only; nothing pushed, no remotes touched).

What shipped: a `[models]` section in `bin/bearconfig` (`use` entries of
`best:<kind>` or exact recipe names; plan through the `State` layer;
setups run `omarchy models use <recipe> --detach` gated on `--yes`;
unknown / non-fitting entries are failed steps; capture records exact
recipe names), the `bin/omarchy-models-fit` table script (routed as
`omarchy models fit`), the `profiles/local-ai.toml` profile, unit tests in
`test/bearconfig/test_models.py`, a shell test
`test/shell.d/local-models-fit-test.sh` stubbing `omarchy-local-ai`, and
docs (a Models section in `docs/bearconfig.md`, a note in
`docs/local-models.md`).

Commits on the branch (in order): `[models]` use schema; plan and apply
with the `--yes` gate and failed steps; capture of the set-up models;
`omarchy-models-fit` with its shell test; the `local-ai` profile; docs;
this file.

## Acceptance checks, real output

Run on `brloh` (Python 3.13.5), NOT an Omarchy box: no `pacman`, no
`omarchy-*` helpers, no `omarchy-local-ai`, no Hyprland session. The awk
here is mawk 1.3.4, not gawk (matters below). `$OMARCHY_PATH` was set to
the checkout for the live runs, as the dev channel does.

### 1. Unit tests in `test/bearconfig/`

```
$ python3 -m py_compile bin/bearconfig
(no output, rc=0)

$ python3 -m unittest discover test/bearconfig
Ran 156 tests in 0.601s

OK
```

124 before this spec, 156 after: the 32 new tests in
`test_models.py` cover the schema (entries load, every kind accepted,
`best:code` / `Best:text` / bare `best` / `best text` / unknown key /
non-list all rejected, `check` lists the entries, emit round-trips), the
plan (no-op when set up, detached setup with `--json`-shaped argv,
download size in the step text when the catalog sizes it, unknown recipe
and does-not-fit as failed steps, `best:<kind>` resolution per kind, no
best for a kind, duplicate entries planned once, missing helper /
unreadable catalog / unreadable status as notes, the plan marks a step
that will fail), apply (setup only under `--yes`, accepting the prompt is
not enough and the skip is printed, a failed step exits 1 and runs
nothing, dry-run prints the plan and issues no command), and capture
(exact names, never `best:`, note when `omarchy-models` is absent or
unreadable, a model being removed left out with a note, capture-then-plan
round trip is empty, the captured file passes `check`). Plus one line in
`test_profiles.py`: the shipped-profiles list gains `local-ai`.

### 2. The new shell test

```
$ bash test/shell.d/local-models-fit-test.sh
ok - the table has a header row
ok - recipes are sorted fitting ones first
ok - fits and best columns read yes, no, ? and *
ok - memory, context and speed columns show numbers or dashes
ok - --json passes the listing through
ok - omarchy models fit routes to the same table
ok - an empty catalog says there are no recipes
ok - a failed listing exits nonzero
ok - a missing engine says so and exits 1
rc=0
```

It stubs `omarchy-local-ai` with a canned `list --json` (four recipes: a
non-fitting one first in the catalog, a fitting best text one, a best
image one, one the catalog measured not at all) and asserts the sort,
the columns, the `*` best marker, `?` for an unmeasured `fits`, `--json`
passing the listing through byte for byte, the router reaching the same
table via `omarchy models fit`, and the missing-engine and failed-listing
exits.

The pre-existing `test/shell.d/local-models-test.sh` also still passes
here (rc=0, its launcher/warmup/panel checks included), so the new script
and section did not disturb the models machinery around them.

### 3. `bearconfig check` accepts the profile

```
$ OMARCHY_PATH=$PWD python3 bin/bearconfig check profile:local-ai
local-ai (version 1)
  packages: 8 native, 0 aur, 0 remove
  defaults: shell=fish
  models: best:text
ok
rc=0
```

`bearconfig profiles` lists it with its description.

### 4. Live apply plan and capture (this box)

```
$ OMARCHY_PATH=$PWD python3 bin/bearconfig apply profile:local-ai --dry-run
Plan for local-ai (from .../profiles/local-ai.toml):

packages:
  unsupported here: omarchy-pkg-present not found
defaults:
  unsupported here: omarchy-setup-beararchy-fish not found
models:
  unsupported here: models (omarchy-models not found)

Nothing to do.
rc=0

$ HOME=$(mktemp -d) OMARCHY_PATH=$PWD python3 bin/bearconfig capture "$t/m.toml" --sections models
Wrote /tmp/tmp.XhAWuAGLSw/m.toml
models: unsupported here (omarchy-models not found)
rc=0
```

Missing helpers produce notes, not crashes, exactly as the bearconfig
spec requires; the captured file carries only version and name.

### 5. `omarchy-models-fit` live (stubbed engine)

```
$ PATH="$stub:$PATH" bin/omarchy-models-fit
RECIPE               KIND   MEM_GIB  CONTEXT  TOK_S  FITS  BEST
qwen3.8-27b-gufo     text   21.2     131072   41.5   yes   *
image-maker          image  12       -        -      yes   *
deepseek-v4p1-flash  text   141      262144   74     no
rc=0
```

`--json` passes the canned listing through unchanged; with an empty `PATH`
(no `omarchy-local-ai`) it prints
`omarchy-local-ai is not installed, so there are no recipes to list` to
stderr and exits 1; `omarchy models fit --help` renders the summary and
args from the metadata:

```
Usage:
  omarchy models fit [--json]

Show the local model recipes and which fit this machine, fitting ones first
```

The bin metadata lint reproduced from `test/cli` (summary present, no
`omarchy:binary=`, no empty `omarchy:args=`, no removed fields, no false
booleans) passes for every executable `omarchy-*` in `bin/`, the new
script included.

### 6. `git diff --check`, status

```
$ git diff --check
(no output, rc=0; working tree clean)
$ git status --short
(no output)
```

## Spec vs. code: choices made where the spec was open

- **Which command the State layer reads**: `omarchy-models status --json`
  and `list --json` (the routed command script, as the spec's capture
  clause words it), and setups run `omarchy-models use <recipe> --detach`
  so the podman/pkexec/launcher handling in `bin/omarchy-models` still
  applies.
- **Which command `omarchy-models-fit` reads**: `omarchy-local-ai list
  --json` directly, because the spec's test stubs `omarchy-local-ai`;
  the presence check the spec asks for is on `omarchy-local-ai`. Calling
  `omarchy-models` here would also have recursed through the router when
  invoked as `omarchy models fit`.
- **`omarchy models fit` routing comes for free**: the router resolves
  the longest route first, so `bin/omarchy-models-fit` is reachable as
  `omarchy models fit` and shadows nothing (the engine has no `fit`
  subcommand; `omarchy models use best text` still reaches the engine).
  The script is not hidden, so it lists in `omarchy` help under the
  `models` group.
- **"Reported as a failed step"** means: the plan carries an action that
  fails at apply without running anything (`use ghost-model`), printed as
  `FAILED: use ghost-model (unknown recipe)`, listed under Failed steps,
  and apply exits 1. In a dry-run the plan line says
  `use ghost-model (will fail: unknown recipe)`. Environment failures
  (missing helper, unreadable catalog/status) are notes instead, in line
  with every other section.
- **The `--yes` gate is separate from the prompt**: accepting the
  interactive `Apply this plan?` prompt still skips model setups, with a
  `skipped (pass --yes to download the weights): ...` line per step; only
  `--yes` runs them. Skips do not fail the run; unknown or non-fitting
  recipes do.
- **Download size**: read from the catalog entry's `download_bytes` (the
  field name `status.json`'s `update` object uses) and rendered as
  `~53.5 GiB`-style text in the plan line; absent or zero means no size
  is shown. Memory falls back `ram_gib // memory_gib` the way the agents
  panel reads it.
- **Capture keeps a failed model** (a set-up model whose unit is
  `failed` is still set up) and drops only one being `removing`, with a
  note per dropped recipe.
- **Bare `best` is a schema error**: the engine's own keyword, so no
  recipe can carry the name; `best:` (no kind) is an unknown-kind error.
- **`omarchy-models-fit` numbers print as the catalog gives them**
  (tostring via jq), `-` where the catalog measured nothing, `?` for an
  absent `fits`, sorted fits-first with the catalog order kept within the
  groups; the table is plain awk, no TTY involved (the tests run it with
  stdin from /dev/null).

## Not verified here

- **The real `omarchy-local-ai` JSON**: no Omarchy box, so every engine
  read ran against unit-test fakes and shell-test stubs. Field names
  (`id`, `kind`, `fits`, `best`, `memory_gib`, `context`,
  `decode_tok_s`, `download_bytes`) come from the shell's own readers
  (`shell/plugins/local-models/Models.qml`, `Panel.qml`,
  `bin/omarchy-models-launchers`, `docs/local-models.md`); the exact
  `list --json` of the installed package is unverified, as is a real
  `omarchy models use --detach` (pkexec, download, launchers).
- **`./test/cli`**: attempted, does not pass on this box for a
  pre-existing reason before reaching anything this spec touched — the
  router's embedded awk program needs gawk and this box has mawk
  (`awk: line 77: syntax error`), so the `commands` listing check fails
  after the first four checks pass. UNVERIFIED (needs omarchy box):
  `./test/cli` green with the new script registered.
- **`./test/shell` (full suite) and `./test/all`**: not run; per
  `AGENTS.md` they need an Omarchy machine. The new shell test and the
  sibling `local-models-test.sh` were run individually here and pass.
  UNVERIFIED (needs omarchy box): the full suites.
- **shellcheck**: not installed on this box; `bash -n` passes for the new
  script and the new shell test.

## Run instruction vs. spec

The run instructions said to write this record into
`specs/profiles/RESULT.md`; the spec's Done-when says
`specs/local-ai/RESULT.md` (where every earlier spec put its record, and
where `specs/profiles/RESULT.md` already holds the profiles spec's
acceptance). The full record lives here, and a short pointer section was
appended to `specs/profiles/RESULT.md` so both readings are covered
without overwriting the profiles record.
