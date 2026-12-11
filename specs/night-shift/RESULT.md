# Night shift: result

## What changed

- `bin/omarchy-night-shift`: `on|off|toggle|status|report|queue` (plus internal `worker`, `watch`). State in `~/.local/state/omarchy/night-shift/state.env`, written before anything changes.
- `themes/beararchy-night/colors.toml`: night palette (colors only, like the house theme; no preview.png).
- `default/hypr/bindings/utilities.lua`: `SUPER + CTRL + J` runs `omarchy-night-shift toggle`. `SUPER + CTRL + N` is already Network, so a free key was used (G, J, M, Q, U, Y were unbound; J chosen).
- `default/i18n/en/keybindings.json`: "Toggle night shift". `default/i18n/en/cli.json`: `nightShift.report.*` (notification strings). Other languages untouched.
- `test/shell.d/night-shift-test.sh`: stubbed shell tests. `docs/night-shift.md`: docs.

## Commands run (real results)

- `bash test/shell.d/night-shift-test.sh`: 10 of 10 `ok` (on records state; double on safe; off restores; empty night reports "Nothing ran"; off when not on is a no-op; queued work holds idle and runs `bearcub conductor run`; a pre-existing stay-awake survives; crash then off restores (partial state and a hand-written state file); report parses a run-dir fixture; the unlock watcher ends the night; empty window reports "Nothing ran").
- `bash -n bin/omarchy-night-shift`: ok.
- `python3 scripts/i18n-sync.py extract-scan`: 0 candidates after moving the notification strings to `omarchy-i18n`. `bash test/shell.d/i18n-test.sh`: 0 `not ok`.
- `./test/cli`: FAILS here at "commands lists documented commands" with `awk: line 77: syntax error` (this machine's awk is not gawk). I did not compare against a clean main, so I cannot say the failure is pre-existing, only that the error is awk syntax in a test helper, not in this script.
- `test/shell.d/theme-staging-test.sh`: fails here ("magick: unable to read font `omarchy'"), an environment problem. `hyprland-binding-conflicts-test.sh` and `keybindings-menu-test.sh` could not run: no `lua` installed.
- shellcheck is not installed; not run.

## Fixture format

The report fixture follows `runState` in `~/coding/bearcub/internal/conductor/runner.go` (`spec`, `state` done|failed|running, `branch`, `started_at`, `failed_role`, `failed_reason`, `primary.harness`, `panel`) and the run dir layout `.bearcub/runs/<spec>-<ts>/{state.json,review.md,opinions/*.md}` from `docs/features/conductor.md`. I found no real run dir on this machine, so the fixture is built from the code, not from a recorded run.

## Unverified

- Never run against a live session (per spec): real `omarchy-theme-set beararchy-night`, whether the theme dir name resolves, power profile change, the real lock and unlock flow, `omarchy-hyprland-session-locked` behaviour at unlock, `setsid -f` background workers, the notification and its floating-terminal action, a real `bearcub conductor run`.
- No Quickshell panel was written; the dawn report is a notification plus the terminal report. The theme crossfade is whatever `omarchy-theme-set` already does.
- The Lua binding and the keybindings catalog test were not run (no `lua`).

## Open questions

- The spec says `bearcub run`; the installed CLI's command is `bearcub conductor run <spec>`, which is what is called.
- "Queued specs" has no bearcub equivalent, so the queue is a plain file in the night-shift state dir. Say if it should come from somewhere else (for example every `specs/*/spec.md` without a run).
- bearcub's review prompt does not request a verdict line, so report verdicts are only shown when a reviewer happened to write one.
- `SUPER + CTRL + J` instead of N, since N is taken.
