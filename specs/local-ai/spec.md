# Local AI, declaratively

## Finding
Upstream already ships hardware-aware local models: `omarchy models list --json` marks which recipes fit this machine, `omarchy models use best text|image|video|music` picks the best fit, and the agents panel shows them. A second dashboard would duplicate it. Beararchy's missing piece is declarative setup and a terminal-friendly view.

## Work
1. `[models]` section in `bearconfig` (depends on the profiles spec being merged; edit `bin/bearconfig` after it):
   - `use = ["best:text", "qwen3.8-27b-gufo"]`: each entry is `best:<kind>` (kind in text|image|video|music) or a recipe name.
   - `plan`: read `omarchy models status --json` / `list --json` through the `State` layer; an entry already set up is a no-op; an unknown recipe, or one whose `fits` is false, is reported as a failed step, never silently skipped; setting up runs `omarchy models use <x> --detach` (needs network and disk: planned as a step that requires `--yes`, and is listed with the download size when `list --json` provides it).
   - `capture`: records the set-up recipes of `status --json` as exact recipe names (not `best:`), skipping with a note when `omarchy-models` is absent.
   - `remove` of models is out of scope; `apply` never removes weights.
2. `omarchy-models-fit` (new `bin/` script, with `# omarchy:summary=`): prints a plain table from `omarchy models list --json`: recipe, kind, memory GiB, context, decode tok/s, fits yes/no, best marker, sorted fits-first. `--json` passes through. Works with no TTY. If `omarchy-local-ai` is missing it says so and exits 1.
3. Profile: add `profiles/local-ai.toml` (includes `profile:base`, `[models] use = ["best:text"]`).
4. Tests: unit tests with a fake `State` for the models section (no-op when set up, unknown recipe, does-not-fit, capture round trip, dry-run makes no changes); a shell test under `test/shell.d/` for `omarchy-models-fit` using a stub `omarchy-local-ai` that returns a canned `list --json`.
5. Docs: a "Models" section in `docs/bearconfig.md` and a short note in `docs/local-models.md`.

## Out of scope
New inference engines, benchmark comparisons, a TUI, changes to the `omarchy-local-ai` package, the `bear` repo.

## Done when
Unit tests and the new shell test pass, `bearconfig check` accepts `profiles/local-ai.toml`, `git diff --check` clean, `specs/local-ai/RESULT.md` records real outputs and anything unverified.
