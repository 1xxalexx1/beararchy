# Tower HUD

The bar widget `omarchy.tower-hud` (`shell/plugins/tower-hud/`) draws one window per bearcub conductor run. It polls `omarchy-tower-status` every 5 seconds (middle click refreshes). It is not on the default bar; add `{ "id": "omarchy.tower-hud" }` to a bar section.

## omarchy-tower-status

Prints `{counts, agents, problems}` read from `<project>/.bearcub/runs/*/state.json` (arguments, else `$OMARCHY_TOWER_RUNS`, else `~/coding/*/.bearcub/runs`; `--max-age=<hours>`, default 24, drops old finished and stale runs).

| bearcub `state` | HUD state | window |
|---|---|---|
| `running` | `working` | lit |
| `waiting` | `waiting` | red |
| `done` | `idle` | dim |
| `failed` | `failed` | grey |
| `running`/`waiting` with `updated_at` older than 2 minutes | `stale` | grey |
| anything else | `unknown` | grey |

Stale is bearcub's rule (a run that lost its conductor; see bearcub `docs/features/conductor.md`). The agent carries `stale: true`, `raw_state` keeps what the file says, and it is counted in `counts.stale`, not as working or waiting. A state file without `updated_at` (older bearcub) is never stale. Sort order: waiting, working, stale, idle, failed, unknown; newest first inside a state.

Each agent has `verdict` (`verdict`, else `reviewer.verdict`, else empty) and `log`: the `log` field of state.json when that file exists, else the newest `*.log` in the run directory, else `summary.md`.

## The widget

Hover lists every run: state, spec, age, the failure reason for failed runs, `(stale: no heartbeat)` for stale ones and `[approve|changes|reject]` when there is a verdict. Click opens the `log` of the first run that has one (waiting first) with `omarchy-launch-tui ... less +F <log>`.

Tests: `test/shell.d/tower-status-test.sh` (script over fixtures in bearcub's state.json format), `test/shell.d/tower-hud-test.sh` (Model.js under node).
