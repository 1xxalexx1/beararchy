# Ask the tower — Result

## What changed

- `bin/omarchy-ask-the-tower` — Bash CLI entrypoint (`#!/bin/bash` with `# omarchy:summary=`, `# omarchy:args=`, `# omarchy:examples=`) delegating to `default/ask-the-tower/ask_the_tower.py`.
- `default/ask-the-tower/ask_the_tower.py` — Full implementation (Python 3.11+ stdlib only):
  - Gathers context from `bearconfig capture` (sanitized against secret patterns and private-key blocks), `bearconfig profiles`, `docs/bearconfig.md` schema sections (with `[hooks]`/`[dotfiles]` stripped from the schema prompt), and available theme folders under `themes/`.
  - Selects one installed vendor CLI in default preference order `claude -p`, `agy -p`, `vibe -p`, `codex exec` (with `hermes -z` and `opencode run` also available when explicitly configured), configurable via `--harness`/`--model`/`--thinking`, `ASK_THE_TOWER_HARNESS` (or `OMARCHY_ASK_THE_TOWER_HARNESS`) / `ASK_THE_TOWER_MODEL` / `ASK_THE_TOWER_THINKING` / `ASK_THE_TOWER_TIMEOUT`, and `~/.config/bearcub/ask-the-tower.toml` plus `[adapters.<name>]` overrides from `~/.config/bearcub/conductor.toml`. Never reads vendor credential files or tokens and never calls model HTTP APIs.
  - Runs the chosen harness with `shell=False`, `stdin=DEVNULL`, and an empty temporary working directory so wishes with shell metacharacters or quotes are handled strictly as data.
  - Strips an optional single outer TOML code fence, parses TOML, rejects invalid TOML, rejects disallowed/escape-hatch sections (`[hooks]`, `[shell]`, `[sh]`, `[bash]`, `[exec]`, `[run]`, `[cmd]`, `[command]`, `[commands]`, `[script]`, `[scripts]`, `[dotfiles]`) and non-`profile:` includes (and checks included profiles recursively), normalizes a missing `version = 1`, and validates the temp file with `bearconfig check`.
  - Runs `bearconfig apply <tmp> --dry-run` to show the diff against current machine state; exits 0 cleanly on `Nothing to do.` (printing any `# unsupported:` note); otherwise prompts with `gum confirm --default=false "Apply this plan?"` (falling back to stdin `[y/N]` when `gum` is absent) and runs `bearconfig apply <tmp> --yes` (never `--allow-hooks`) only on Yes.
  - Logs timestamp, harness, sanitized wish, sanitized fragment, and outcome to `${XDG_STATE_HOME:-~/.local/state}/omarchy/ask-the-tower.log` (mode `0600`).
  - Handles missing harnesses and authentication/non-zero exit errors with explicit setup/login instructions rather than failing silently.
  - Supports `--prompt` for desktop invocation: reads a one-line wish via `omarchy-menu-input`, writes it to a mode-`0600` temp file whose path contains no shell metacharacters, and launches `omarchy-launch-floating-terminal-with-presentation omarchy-ask-the-tower --wish-file <path> --delete-wish-file` so the floating-terminal launcher's `bash -c` never sees raw wish text.
- `bin/omarchy` — Added `GROUP_DESCRIPTIONS[ask]="Ask the tower to turn a wish into a bearconfig plan"`.
- `default/omarchy/omarchy-menu.jsonc` and `default/i18n/en/menu.json` — Added the root menu entry `ask-the-tower` ("Ask the tower") with no `aliases`.
- `default/hypr/bindings/utilities.lua` and `default/i18n/en/keybindings.json` — Added `SUPER + CTRL + Q` ("Ask the tower") on the `Super + Ctrl + key` system-menus plane.
- `test/ask-the-tower/test_ask_the_tower.py` — 16 end-to-end tests driving `bin/omarchy-ask-the-tower` with the real `bin/bearconfig` and stub harnesses/helpers.
- `docs/ask-the-tower.md` — Reference documentation including launch methods, validation pipeline, harness configuration, and the privacy note.

## Deviations from spec design

- `[dotfiles]` and non-`profile:` `include` paths are rejected alongside `[hooks]` and `[shell]`-style escape hatches, because a text-only wish has no `.files/` directory and should not be able to copy arbitrary paths from disk or include arbitrary TOML files outside configured profiles.
- When `gum` is not installed on `PATH`, confirmation falls back to a stdin `[y/N]` prompt (still defaulting to No on empty input or EOF) rather than failing on minimal/headless hosts; when `gum` is present, `gum confirm --default=false "Apply this plan?"` is always used.
- Desktop `--prompt` mode passes the wish via a private mode-`0600` `--wish-file` (deleted immediately upon read via `--delete-wish-file`) instead of passing raw wish text on the `omarchy-launch-floating-terminal-with-presentation` command line, because that helper interpolates `$*` into `bash -c`.

## Commands run and real results

### 1. New test suite + existing bearconfig suite

```text
$ python3 -m unittest discover -v test/ask-the-tower && python3 -m unittest discover test/bearconfig
test_declined_does_not_apply (test_ask_the_tower.AskTheTowerTestCase.test_declined_does_not_apply) ... ok
test_desktop_prompt_handoff_uses_safe_wish_file (test_ask_the_tower.AskTheTowerTestCase.test_desktop_prompt_handoff_uses_safe_wish_file) ... ok
test_escape_hatches_rejected (test_ask_the_tower.AskTheTowerTestCase.test_escape_hatches_rejected) ... ok
test_fenced_fragment_without_version_is_normalized_and_checked (test_ask_the_tower.AskTheTowerTestCase.test_fenced_fragment_without_version_is_normalized_and_checked) ... ok
test_good_plan_applied_after_yes (test_ask_the_tower.AskTheTowerTestCase.test_good_plan_applied_after_yes) ... ok
test_harness_auth_error_prints_login_hint (test_ask_the_tower.AskTheTowerTestCase.test_harness_auth_error_prints_login_hint) ... ok
test_harness_exits_nonzero (test_ask_the_tower.AskTheTowerTestCase.test_harness_exits_nonzero) ... ok
test_harness_missing_prints_setup_instructions (test_ask_the_tower.AskTheTowerTestCase.test_harness_missing_prints_setup_instructions) ... ok
test_harness_preference_order_and_config (test_ask_the_tower.AskTheTowerTestCase.test_harness_preference_order_and_config) ... ok
test_invalid_toml_rejected (test_ask_the_tower.AskTheTowerTestCase.test_invalid_toml_rejected) ... ok
test_out_of_schema_section_and_key_rejected (test_ask_the_tower.AskTheTowerTestCase.test_out_of_schema_section_and_key_rejected) ... ok
test_prompt_and_log_contain_no_secret_fixtures (test_ask_the_tower.AskTheTowerTestCase.test_prompt_and_log_contain_no_secret_fixtures) ... ok
test_prose_reply_rejected (test_ask_the_tower.AskTheTowerTestCase.test_prose_reply_rejected) ... ok
test_shipped_profile_wish_and_unsupported_noop (test_ask_the_tower.AskTheTowerTestCase.test_shipped_profile_wish_and_unsupported_noop) ... ok
test_stdin_fallback_defaults_to_no (test_ask_the_tower.AskTheTowerTestCase.test_stdin_fallback_defaults_to_no) ... ok
test_wish_with_shell_metacharacters_and_quotes_handled_safely (test_ask_the_tower.AskTheTowerTestCase.test_wish_with_shell_metacharacters_and_quotes_handled_safely) ... ok

----------------------------------------------------------------------
Ran 16 tests in 68.055s

OK
............................................................................................................................................................
----------------------------------------------------------------------
Ran 156 tests in 1.966s

OK
```

### 2. i18n, menu guards, JSONC parsing, syntax, and metadata checks

```text
$ jq . default/i18n/en/menu.json >/dev/null && jq . default/i18n/en/keybindings.json >/dev/null && echo "json ok" && bash test/shell.d/i18n-test.sh >/tmp/i18n-after.log 2>&1; echo "i18n-test rc=$?"; tail -n 15 /tmp/i18n-after.log
json ok
i18n-test rc=0
ok - sync detects changed English and missing chapters
ok - extract-scan finds embedded English literals
ok - keybinding descriptions are extracted from the bind calls
ok - extract-scan catches any display property, ternaries, and phrase lists
ok - collect rejects a sidecar naming another locale
ok - collect accepts an empty patch with a truthful sidecar
ok - collect rejects completion for units not in the tree
ok - collect accepts the completion record of a pruned unit
ok - a pruned unit leaves the manifest
ok - collect rejects a patch that creates a symlink
ok - collect rejects a patch that creates an executable file
ok - collect rejects a rename patch from outside the locale
ok - collect accepts a valid patch with regular-file edit, creation, and deletion
ok - valid edit patch updates existing translation
ok - every registry locale exists in glibc SUPPORTED

$ bash test/shell.d/menu-guards-test.sh >/tmp/menu-guards.log 2>&1; echo "menu-guards rc=$?"; tail -n 10 /tmp/menu-guards.log
menu-guards rc=0
ok - omarchy-theme-extras lists every clone and nothing else
ok - omarchy-theme-update pulls each clone by its whole path
ok - a batch over an unchanged package database answers from the stored set without asking pacman
ok - installs, removals and upgrades reach the very next batch
ok - the stamp follows the database pacman.conf's DBPath names
ok - a set read while pacman holds its lock is used once and never stored
ok - a set read across a transaction that lands mid-read is used once and never stored
ok - a set from a failed pacman query is never stored
ok - a set stored under another database stamp is ignored and replaced
ok - a batch without a runtime dir asks pacman and stores nothing

$ bash -n bin/omarchy-ask-the-tower bin/omarchy && python3 -m py_compile default/ask-the-tower/ask_the_tower.py && git diff --check && echo "syntax+whitespace ok"
syntax+whitespace ok

$ node -e '... MenuModel.parseMenuJsonc ...'
{"id":"ask-the-tower","parent":"root","kind":"action","icon":"󱚤","iconFont":"","label":"Ask the tower","title":"","target":"","description":"Turn a wish into a bearconfig plan","action":"omarchy-ask-the-tower --prompt","provider":"","aliases":[],"searchTerms":[],"when":"","checked":"","disabled":"","alt":"","ctrl":"","important":false}

$ python3 - <<'PY' (bin/omarchy-ask-the-tower header metadata lint matching test/cli)
metadata lint ok: ['# omarchy:summary=Turn a plain-English wish into a validated bearconfig plan', '# omarchy:args=[--prompt] [--harness NAME] [--yes] "<wish>"', '# omarchy:examples=omarchy ask the-tower "install blender" | omarchy-ask-the-tower "set up a dev machine"']
```

### 3. Pre-existing baseline failures on this host (not caused by this change)

- `bash test/cli`: fails before reaching metadata checks because `awk` on this host is `mawk`, not `gawk` (`awk: line 77: syntax error at or near ,`).
- `bash test/shell.d/menu-test.sh`: fails on the unmodified base commit (`9569c68ea`) at `[stdin]:258` (`MenuModel.js:423 TypeError: Cannot read properties of undefined (reading 'label')`), a pre-existing upstream/fork test-debt issue.

## What is unverified

- **Live Quickshell Super+Space menu and `omarchy-menu-input` UI**: not running a Hyprland/Quickshell desktop session on this host.
- **Live Hyprland keybinding (`Super + Ctrl + Q`) and `test/shell.d/hyprland-binding-conflicts-test.sh`**: `lua` and `xkbcli` are not installed on this host (verified by grepping all `default/hypr/bindings/*.lua` that `SUPER + CTRL + Q` is unused).
- **Real `gum confirm --default=false` TUI**: `gum` is not installed on this host (covered with a stub `gum` verifying exact flags and exit-code handling).
- **Live end-to-end invocation against real vendor CLIs (`claude`, `agy`, `vibe`, `codex`)**: only stub harnesses were executed in tests (no live model calls or network traffic were made; CLI flags were verified against `bearcub/internal/conductor/adapters.go` and local `claude --help`, `agy --help`, `vibe --help`; `codex exec` is from `bearcub`'s documented adapter).
- **Full `./test/cli` and `./test/shell` on an Omarchy Arch box** (with `gawk`, `lua`, `gum`, `xkbcli`, `shellcheck`).

## Open questions

- Should `Super + Ctrl + Q` stay as the default keybinding for Ask the tower, or do you prefer a different free chord on the `Super + Ctrl` plane (other free letters: `G`, `J`, `M`, `U`, `Y`)?
- Should Ask the tower ever expose a second mode or flag that allows `bearconfig` `[dotfiles]` or user-defined profiles containing `[hooks]`, or keep the strict declarative-only block permanently?
- Non-English `default/i18n/<lang>/menu.json` and `keybindings.json` catalogs were left untouched per repository policy (`i18n-test.sh` passes in structural mode); run the i18n sync workflow when ready to localize "Ask the tower".
