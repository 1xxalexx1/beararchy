# dawn-panel result

## What changed

- `config/omarchy/shell.json`: `omarchy.tower-hud` added to the bar `right` section, directly after `omarchy.agents`, same `{ "id": ... }` style. Documented in `shell/plugins/bar/README.md` (widget table) and `manual/05-the-top-bar.md` (click table).
- `bin/omarchy-night-shift`: `report --json` added (one object: `ran`, `since`, `finished[]`, `failed[]`, `running[]`, `waits[]`; untranslated). `off` now also runs `omarchy-shell -q shell summon omarchy.dawn-report` after the notification. The `off` path is the one the first-unlock watcher execs, so first unlock shows the panel too.
- New overlay plugin `shell/plugins/dawn-report/` (`manifest.json`, `Model.js`, `DawnReport.qml`), modelled on `emojis`/`reminders` (OverlayWindow, menu surface tokens, Escape/Enter/outside click dismiss). Runs `omarchy-night-shift report --json`. Listed in `shell/plugins/README.md`.
- i18n (English only): `dawnReport.*` keys in `default/i18n/en/shell.json`; menu entries in `default/i18n/en/menu.json`.
- Menu (`default/omarchy/omarchy-menu.jsonc`): `system.night-shift` (submenu) with `.on`, `.off` (both gated on `omarchy-night-shift status`) and `.report` (summons the panel); `setup.security.remote-agent-setup` / `remote-agent-remove` (gated on `/var/lib/omarchy/remote-agent.state`), run in a floating terminal like `omarchy-remote`. "Ask the tower" already existed as a root entry (`omarchy-ask-the-tower --prompt`), so it was left as is.
- Tests: `test/shell.d/night-shift-test.sh` extended (json report, empty json, off summons the panel); new `test/shell.d/dawn-report-test.sh` (manifest, i18n keys, tower on default bar, Model.js); new `test/shell.d/menu-commands-test.sh` (every `omarchy-*` command in menu action/when/checked/disabled exists in `bin/`, every summoned `omarchy.*` plugin has a manifest, the new entries are present).

## Commands run (real results)

- `night-shift-test.sh`, `tower-hud-test.sh`, `tower-status-test.sh`, `plugin-manifest-scan-test.sh`, `manifest-entrypoints-test.sh`, `menu-plugin-test.sh`, `plugin-registry-contract-test.sh`, `plugins-test.sh`, `bar-widget-contract-test.sh`, `i18n-test.sh`, `dawn-report-test.sh`, `menu-commands-test.sh`: all exit 0.
- `git diff --check`, `bash -n bin/omarchy-night-shift`: clean.

## Failures that predate this change (same result on a `git archive HEAD` copy)

- `test/shell.d/menu-test.sh`: node TypeError in `searchScore` (`update.omarchy`/`learn.omarchy` style fixtures no longer exist in this fork's menu).
- `test/shell.d/config-test.sh`: `lua` not installed here.
- `./test/cli`: 4 ok, 1 not ok (`commands lists documented commands`, awk syntax error); identical on the baseline.

## Unverified

- `qmllint`/`qmllint6`, `quickshell`, and `shellcheck` are not installed here; `DawnReport.qml` was never parsed or run. No display, so the panel layout, focus handling, and the `summon` path through a live shell are untested. The QML copies the structure and tokens of `Emojis.qml`, and `Style.font.body/title/heading` exist, but that is by reading, not by running.
- The menu glyph icons (night shift, remote agent) were picked from the Nerd Font range without seeing them rendered.
- Non-English i18n catalogs were not touched (per AGENTS.md); i18n-test passes in its structural mode.
- Only `./test/shell` files listed above were run, not the whole suite.

## Open questions

- Should "Ask the tower" also appear under System/Setup in addition to the root entry? Left as the single root entry.
- The panel is also summoned by `omarchy-night-shift off` run by hand, not only on first unlock; that seemed right but is a choice.
