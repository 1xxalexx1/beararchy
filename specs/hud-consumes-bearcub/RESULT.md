# hud-consumes-bearcub: result

Branch `worktree-agent-a3eaf3d663da78e2b`. Nothing pushed or merged.

## What changed

- `bin/omarchy-tower-status`: `waiting` stays `waiting` (red). New state `stale` (running/waiting with `updated_at` older than 120 s; `stale: true`, `raw_state` keeps the file's value, counted in `counts.stale`, not as working). No `updated_at` or an unparsable one is never stale. Stale runs older than `--max-age` drop out like finished ones. `log` is state.json's `log` when that file exists, else the old newest-log guess, else summary.md. New `verdict` (`.verdict`, else `.reviewer.verdict`). Sort: waiting, working, stale, idle, failed, unknown.
- `shell/plugins/tower-hud/Model.js` (+ comment in `BarWidget.qml`): tooltip shows `(stale: no heartbeat)` and `[verdict]`; click already opens `log`, now the one bearcub names. Stale paints grey (the existing non-working colour path).
- `bin/omarchy-night-shift`: `queue add|list|rm` (and bare `queue`, bare `queue SPEC...` = add) call `bearcub queue ...` in the project dir; the worker runs `bearcub queue run`; pending count comes from `<project>/.bearcub/queue.json`. One-time import of the old plain-file queue (renamed `queue.imported`, refused lines kept in `queue.import-failed`; skipped if bearcub is not on PATH). Report uses `verdict`/`reviewer.verdict`/`panel[].verdict` (falls back to the old review.md grep when absent), marks stale runs (own "Stale" section, own `stale[]` in `--json`, `OMARCHY_NIGHT_SHIFT_NOW` clock override) and waiting runs ("waiting for input", `running[].waiting`), and lists pending queue items from queue.json.
- Dawn panel: `shell/plugins/dawn-report/Model.js`, `DawnReport.qml`, `default/i18n/en/shell.json` (`dawnReport.stale`) show the stale section and waiting marker, so the new JSON key is not silently dropped.
- Docs: `docs/night-shift.md` updated; `docs/tower-hud.md` is new (there was no HUD doc).
- Tests: `tower-status-test.sh` (stale, waiting, boundary at exactly 2 min, finished never stale, bad heartbeat, log preference, verdict, old-format), `tower-hud-test.sh`, `dawn-report-test.sh`, `night-shift-test.sh` (stub `bearcub` keeping a real-format queue.json: add/list/rm delegation, worker runs `queue run`, import once, new-format fixture with verdicts/panel/stale/waiting, old-format never stale).

Fixtures were built from `runState`/`Queue` in bearcub's `internal/conductor/runner.go` and `queue.go`, and its `docs/features/conductor.md`.

## Commands run (real results)

```
bash test/shell.d/tower-status-test.sh        exit 0, 34 ok, 0 not ok
bash test/shell.d/tower-hud-test.sh           exit 0, 21 ok
bash test/shell.d/dawn-report-test.sh         exit 0, 18 ok
bash test/shell.d/night-shift-test.sh         exit 0, 14 ok
bash test/shell.d/menu-commands-test.sh       exit 0, 10 ok
bash test/shell.d/plugins-test.sh             exit 0, 2 ok
bash test/shell.d/plugin-manifest-scan-test.sh exit 0, 24 ok
bash test/shell.d/i18n-test.sh                exit 0, 417 ok
bash -n bin/omarchy-night-shift bin/omarchy-tower-status   ok
git diff --check                              clean
./test/cli                                    FAILS: "commands lists documented commands" (the
  `omarchy commands` output; same failure the tower-hud RESULT recorded on this host, not investigated)
```

## Unverified

- No real bearcub was run. `bearcub queue` and `queue run` were only exercised through a stub that imitates the documented behaviour; the real list output format was not parsed (night shift passes it through).
- No display: QML (`BarWidget.qml`, `DawnReport.qml`) never loaded; qmllint/quickshell not run; the stale glyph colour and tooltip rendering are unseen.
- Real state.json files from a live run were not read; only fixtures built from the Go structs.
- The real lock/unlock flow, notifications and `omarchy-launch-tui` click path were not exercised.
- Existing quirk left alone: `OMARCHY_NIGHT_SHIFT_PROJECT` overrides `--project` in `report`.
- Non-English i18n catalogs do not have `dawnReport.stale` (English fallback expected; i18n-test passes).
