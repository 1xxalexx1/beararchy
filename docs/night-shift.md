# Night shift

`omarchy-night-shift` puts the machine into a night run and puts everything back in the morning.

```
omarchy-night-shift on [--project DIR]   # start (SUPER + CTRL + J toggles)
omarchy-night-shift off                  # restore everything, show the dawn report
omarchy-night-shift toggle
omarchy-night-shift status               # "on" or "off", then details
omarchy-night-shift report [--all|--since EPOCH] [--project DIR]
omarchy-night-shift queue [list]         # list bearcub's queue of the project
omarchy-night-shift queue add SPEC...    # bearcub queue add (bare SPEC... also adds)
omarchy-night-shift queue rm SPEC        # bearcub queue rm
```

## What `on` does

In this order, after recording what it is about to change:

1. Switches the theme to `beararchy-night` (`themes/beararchy-night`, a dimmer take on the house palette) with `omarchy-theme-set`, so whatever transition that command does applies. Nothing extra is added.
2. Sets the power profile to `power-saver` with `powerprofilesctl`. It does not touch the remembered AC/battery profile in `~/.local/state/omarchy/powerprofiles`.
3. If specs are queued: holds idle and suspend off with `omarchy-toggle-idle stay-awake` (the same stay-awake flag as the menu toggle) and starts a background worker that runs `bearcub queue run` from the project directory (one spec at a time, in order; a failed spec stays marked failed in bearcub's queue and is skipped). bearcub is called, never reimplemented. The worker releases the hold when it ends. A stay-awake the user already had is never released.
4. Starts a watcher that waits for the lock and then the first unlock, and runs `off` then.
5. Locks with `omarchy-system-lock`. The lock screen and its auth path are not touched.

A second `on` while the night is on prints "already on" and changes nothing, so the recorded originals are never overwritten with night values.

## The queue

The queue is bearcub's: `<project>/.bearcub/queue.json`, managed with `bearcub queue add|list|rm|run` (see bearcub's `docs/features/conductor.md`). `omarchy-night-shift queue add|list|rm` run those commands in the project directory, so a relative spec path or a spec name resolves the way bearcub resolves it, and bearcub's refusals (no such spec, already queued) come back as the exit status. The old form `omarchy-night-shift queue SPEC...` still adds, and bare `queue` lists. Queued work is counted from `queue.json` (pending items only).

One-time import: if the old plain file `~/.local/state/omarchy/night-shift/queue` (one spec path per line, from older versions) exists, the next `queue`, `on` or worker run adds each line with `bearcub queue add` and renames the file to `queue.imported`. Lines bearcub refused are kept in `queue.import-failed` with a warning. If `bearcub` is not on PATH the file is left alone for a later import.

The project directory is `--project`, else `$OMARCHY_NIGHT_SHIFT_PROJECT`, else `$OMARCHY_PATH`. It is recorded at `on`.

## State and crash safety

`~/.local/state/omarchy/night-shift/state.env` holds `key=value` lines: `active`, `started_epoch`, `project`, `orig_theme`, `orig_profile`, `orig_stay_awake`, `stay_changed`. It is written, atomically, before the first change. `off` restores from it alone, so a crash at any point leaves enough to restore: run `omarchy-night-shift off`. If a restore step fails, the state stays active and a second `off` retries.

The worker log is `worker.log` in the same directory.

## The dawn report

`off` (or the first unlock) prints the report and sends a notification with a summary line; the notification action opens `omarchy-night-shift report` in a floating terminal. The report reads `<project>/.bearcub/runs/*/state.json` for runs that started since the night started (`--all` for every run, `--since EPOCH` for a window) and lists:

- Finished: runs with state `done`, the primary harness, the reviewer's verdict (`approve`, `changes` or `reject`, from `verdict`, else `reviewer.verdict`), how many panel opinions were written and their verdicts (`panel[].verdict`). A state file without a verdict (older bearcub) falls back to the first `Verdict:`/`Overall:`/`Recommendation:` line of `review.md`, or says there is none.
- Failed: runs with state `failed`, with bearcub's failed role and reason.
- Still running, with `waiting` runs marked "waiting for input".
- Stale: a run whose state is `running` or `waiting` and whose `updated_at` heartbeat is older than 2 minutes (bearcub's rule: its conductor died). It is not counted as running; the notification summary counts it as failed. A file with no `updated_at` is never stale. `OMARCHY_NIGHT_SHIFT_NOW` (epoch) replaces the clock, for tests.
- Waits for you: done branches (bearcub never merges) to review and merge, failed and stale runs to look at, waiting runs to answer, and pending queued specs that never started (from `queue.json`).

`report --json` has the same content: `finished[]` also carries `verdict` and `panel_verdicts`, `running[]` carries `waiting`, and there is a `stale[]` list.

With no matching runs it says "Nothing ran" and why. It works headless: it needs only `jq` and `date`. There is no Quickshell panel; the notification and terminal report are the delivery.

## Limits

- Runs still going at `off` are not killed; they are listed as running, and the idle hold is released by `off`.
- The unlock watcher gives up if the screen is not seen locked within two minutes of `on`.
- Quickshell panel, live theme crossfade and the real lock/unlock flow were not exercised; see `specs/night-shift/RESULT.md`.

## Tests

`test/shell.d/night-shift-test.sh` runs the script with stubs for every external command, including a `bearcub` stub that keeps a real-format `queue.json` (queue delegation, the one-time import, new and old format reports, stale and waiting runs).
