# tower-hud: result

## What changed

- `bin/omarchy-tower-status` (mode 755): prints JSON `{counts, agents, problems}` from bearcub run directories. Args are runs dirs; else `$OMARCHY_TOWER_RUNS` (colon separated); else `~/coding/*/.bearcub/runs`. `--max-age=<hours>` (default 24) drops old finished runs; running and waiting runs always show. `$OMARCHY_TOWER_NOW` fakes the clock for tests. Needs `jq` and GNU `date`.
- `shell/plugins/tower-hud/` (`manifest.json`, `BarWidget.qml`, `Model.js`): bar widget `omarchy.tower-hud`, modelled on `SystemUpdate.qml` and the weather widget. Polls the script every 5 s (middle click refreshes). Glyph is a battlement row plus a 3x3 grid of windows, one per agent: lit = working, dim = idle, red (`Color.urgent`) = waiting, grey = failed or unknown. Hover tooltip lists every run (state, spec, age, failure reason). Click runs `omarchy-launch-tui --title=... less +F <log>` for the first run that has a log (waiting first, then working, idle, failed).
- Tests: `test/shell.d/tower-status-test.sh` (script over fixtures), `test/shell.d/tower-hud-test.sh` (Model.js under node).
- `shell/plugins/README.md`: one table row.

The widget is NOT added to the default bar layout in `config/omarchy/shell.json` (kept the change off the default bar). Add `{ "id": "omarchy.tower-hud" }` to a bar section to show it.

## bearcub's on-disk format (read from ~/coding/bearcub, `docs/features/conductor.md`, `internal/conductor/runner.go`)

`<project>/.bearcub/runs/<spec>-<timestamp>/state.json` with `state` in `running|done|failed`, `phase` (`primary|reviewer|panel`), `started_at`, `ended_at`, `failed_role`, `failed_reason`, `primary.harness`; logs are `primary.log`, `review.log`, `primary-<n>-<harness>.log`; `summary.md` at the end. No run directories existed on this machine to look at, so the real format is from the source, not from a live run.

Mapping: running -> working, done -> idle, failed -> failed. The script also accepts `waiting|blocked|needs_approval` -> waiting, any other value -> unknown (grey).

## Proposed bearcub additions (not made; bearcub untouched)

1. `state: "waiting"` (or a `waiting_for` field) written when a child blocks on an approval prompt. bearcub runs children as plain processes with output to a log, so it cannot see this today; without it red never lights from real data.
2. A `pid` (or heartbeat mtime) in `state.json`. A crashed conductor leaves `state: "running"` forever (it is SIGKILLed on interrupt), and the HUD shows it as working indefinitely.
3. Optionally a `log` field naming the current log, so the HUD need not pick the newest `*.log`.

## Commands run and results

```
$ bash test/shell.d/tower-status-test.sh      # 18 x "ok - ...", exit 0
  (missing dir, empty dir, default lookup, every state mapping, counts, sort order,
   age cutoff, running kept when old, fractional seconds + UTC offset, log selection,
   corrupt JSON / non-object / missing started_at -> problems, OMARCHY_TOWER_RUNS)
$ bash test/shell.d/tower-hud-test.sh         # 18 x "ok - ...", exit 0
$ bash -n bin/omarchy-tower-status            # syntax ok
$ jq . shell/plugins/tower-hud/manifest.json  # ok
$ test/shell.d/plugins-test.sh                # ok (manifests match registry contract)
$ test/shell.d/plugin-manifest-scan-test.sh, plugin-validate-test.sh   # ok
$ test/shell.d/manifest-entrypoints-test.sh, plugin-registry-contract-test.sh   # SKIP (no Wayland compositor)
$ ./test/cli                                  # FAILS, not caused by this change: mawk
                                              # "awk: line 108: syntax error at or near else" in the
                                              # `omarchy commands` step; "commands lists documented
                                              # commands" fails. Not investigated further.
```

## Unverified

- No `qmllint`, `quickshell`, or `shellcheck` on this host, so `test/shell.d/qmllint-test.sh` (it skips here) and the bar-widget contract test did not run on `BarWidget.qml`. The QML has never been loaded; property names (`bar.barForeground`, `Style.bar.statusSlot`, `Color.urgent`, `BarIconButton.iconComponent`) were copied from neighbouring widgets by reading, not by running.
- No display: glyph look, sizing in the bar, tooltip multi-line rendering, hover and click behaviour are all unseen. No screenshots exist.
- `omarchy-launch-tui ... less +F <log>` is untested in a real terminal.
- The script against a real bearcub run: only fixtures shaped from the Go struct were used.
- `./test/cli` metadata lint for the new script could not be seen because that suite fails earlier on this host (the header has the required `#!/bin/bash` and `# omarchy:summary=`).
