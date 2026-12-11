# Night shift

`omarchy-night-shift` puts the machine into a night run and puts everything back in the morning.

```
omarchy-night-shift on [--project DIR]   # start (SUPER + CTRL + J toggles)
omarchy-night-shift off                  # restore everything, show the dawn report
omarchy-night-shift toggle
omarchy-night-shift status               # "on" or "off", then details
omarchy-night-shift report [--all|--since EPOCH] [--project DIR]
omarchy-night-shift queue [SPEC...]      # add specs to the queue, or list it
```

## What `on` does

In this order, after recording what it is about to change:

1. Switches the theme to `beararchy-night` (`themes/beararchy-night`, a dimmer take on the house palette) with `omarchy-theme-set`, so whatever transition that command does applies. Nothing extra is added.
2. Sets the power profile to `power-saver` with `powerprofilesctl`. It does not touch the remembered AC/battery profile in `~/.local/state/omarchy/powerprofiles`.
3. If specs are queued: holds idle and suspend off with `omarchy-toggle-idle stay-awake` (the same stay-awake flag as the menu toggle) and starts a background worker that runs each queued spec with `bearcub conductor run <spec>` from the project directory. bearcub is called, never reimplemented. The worker releases the hold when the queue is empty. A stay-awake the user already had is never released.
4. Starts a watcher that waits for the lock and then the first unlock, and runs `off` then.
5. Locks with `omarchy-system-lock`. The lock screen and its auth path are not touched.

A second `on` while the night is on prints "already on" and changes nothing, so the recorded originals are never overwritten with night values.

## The queue

`~/.local/state/omarchy/night-shift/queue`, one spec path per line (relative paths resolve against the project directory). `omarchy-night-shift queue specs/foo/spec.md` appends. A spec is removed from the queue when its run starts, so a crash never loops on one spec.

The project directory is `--project`, else `$OMARCHY_NIGHT_SHIFT_PROJECT`, else `$OMARCHY_PATH`. It is recorded at `on`.

## State and crash safety

`~/.local/state/omarchy/night-shift/state.env` holds `key=value` lines: `active`, `started_epoch`, `project`, `orig_theme`, `orig_profile`, `orig_stay_awake`, `stay_changed`. It is written, atomically, before the first change. `off` restores from it alone, so a crash at any point leaves enough to restore: run `omarchy-night-shift off`. If a restore step fails, the state stays active and a second `off` retries.

The worker log is `worker.log` in the same directory.

## The dawn report

`off` (or the first unlock) prints the report and sends a notification with a summary line; the notification action opens `omarchy-night-shift report` in a floating terminal. The report reads `<project>/.bearcub/runs/*/state.json` for runs that started since the night started (`--all` for every run, `--since EPOCH` for a window) and lists:

- Finished: runs with state `done`, the primary harness, the first `Verdict:`/`Overall:`/`Recommendation:` line of `review.md` if there is one (bearcub's review prompt does not ask for a verdict line, so often there is none and the report says so), and how many panel opinions were written.
- Failed: runs with state `failed`, with bearcub's failed role and reason.
- Still running.
- Waits for you: done branches (bearcub never merges) to review and merge, failed runs to look at, and queued specs that never started.

With no matching runs it says "Nothing ran" and why. It works headless: it needs only `jq` and `date`. There is no Quickshell panel; the notification and terminal report are the delivery.

## Limits

- Runs still going at `off` are not killed; they are listed as running, and the idle hold is released by `off`.
- The unlock watcher gives up if the screen is not seen locked within two minutes of `on`.
- Quickshell panel, live theme crossfade and the real lock/unlock flow were not exercised; see `specs/night-shift/RESULT.md`.

## Tests

`test/shell.d/night-shift-test.sh` runs the script with stubs for every external command.
