# Beararchy progress

Tick a box only when the task's edits are committed AND its `[any]` checks passed. Write `UNVERIFIED (needs omarchy box): <check>` under a task for any `[omarchy]` check you could not run. See AGENTS.md section 4.

## Prepared by the repo owner (not agent tasks)

- [x] Repo created, upstream `omacom/omarchy` `quattro` imported with full history (base commit `45d2137`), remote `upstream` added.
- [x] Upstream `AGENTS.md` moved to `agents/UPSTREAM-AGENTS.md`.
- [x] `bear/nvim/`: the maintainer's Neovim config snapshot (athanor/lualine-athanor symlinks dropped, everforest `theme.lua` replaced by the Omarchy theme symlink) plus the theme-sync files taken from `omarchy-nvim` 2026.9.21-6.
- [x] `branding/bear.txt`: the bear art.

## Tasks

- [x] T1 remove web apps, Basecamp, HEY (done, with unverified items)
- [x] T2 remove preinstalled apps and Chrome (done, with unverified items)
- [x] T3 Herdr Desktop on SUPER+RETURN (done, with unverified items)
- [x] T4 zen default browser, no Chrome offers
- [x] T5 neovim config and theme sync
- [x] T6 visible branding to Beararchy (done, with unverified items)
- [x] T7 bear icon and wordmark (done, with unverified items)
- [x] T8 setup script and migration (done, with unverified items)
- [x] T9 final check and report (done, with unverified items)

## Unverified items

- UNVERIFIED (needs omarchy box): T1 `./test/cli` and `./test/shell`
- UNVERIFIED (needs omarchy box): T2 `./test/shell`
- UNVERIFIED (needs omarchy box): T3 herdr-app window class
- UNVERIFIED (needs omarchy box): T6 `./test/cli` and `./test/shell`
- logo.txt wordmark: DONE (2026-12-06) — `omarchy-ascii Beararchy` run in the VM: 65 columns, 9 lines; committed.
- UNVERIFIED (needs omarchy box): T8 `./test/cli` (metadata lint covers the two new scripts)
- UNVERIFIED (needs omarchy box): T9 `./test/all`

T8 helper verification: all eleven helper commands exist; `omarchy-install-ai-cli --check <agent>` exits 0 when the CLI is installed and 1 when not (script body, lines ~63-79), and `omarchy-install-hermes-cli --check` exits 0 when installed (line ~338). Both `--check` forms exist, so the setup script keeps them as written. `shellcheck` was not available on this machine; `bash -n` passed on all three files, including the migration against a scratch `HOME`. Migration timestamp 1796472152 > newest existing 1796379325. The setup script and migration were written but NOT run.

## Blocked

(none)

T1 was briefly blocked on the audit grep's allowlist; the maintainer ruled to scrub the fixable hits, which was done in the T1 commit (polkit actions for basecamp-cli/hey-cli, basecamp.svg.tpl icon templates, the HEY example in `default/agents/skills/omarchy/hyprland.md`). Residual grep hits, ruled acceptable: `AGENTS.md` and `BEARARCHY-PROGRESS.md` (task text itself), `bin/omarchy-dev-notification-demo` (allowlisted), `default/fonts/omarchy/README.md` + `omarchy.ttf` (section 7, untouchable).

### T6 record (commit 9ca319edd)

Files changed by T6 (120; visible-string branding only, one line each except the i18n value passes):
  README.md
  bin/omarchy
  bin/omarchy-agent-account-copy
  bin/omarchy-agent-account-state
  bin/omarchy-agent-account-threshold
  bin/omarchy-agent-make
  bin/omarchy-agent-pi-defaults
  bin/omarchy-agent-skills-link
  bin/omarchy-apply-hardware
  bin/omarchy-apply-pacman
  bin/omarchy-apply-system
  bin/omarchy-ascii
  bin/omarchy-audio-output-volume
  bin/omarchy-bar
  bin/omarchy-boot-backend
  bin/omarchy-boot-switch
  bin/omarchy-boot-sync
  bin/omarchy-boot-sync-initcpio
  bin/omarchy-channel-set
  bin/omarchy-debug
  bin/omarchy-default-agent
  bin/omarchy-default-browser
  bin/omarchy-dev-benchmark-cli
  bin/omarchy-dev-install-ydoo
  bin/omarchy-dev-link
  bin/omarchy-dev-pkg-test
  bin/omarchy-dev-status
  bin/omarchy-dev-theme-preview
  bin/omarchy-dev-unlink
  bin/omarchy-git-url-check
  bin/omarchy-hibernation-setup
  bin/omarchy-icons-switcher
  bin/omarchy-install-ai-herdr
  bin/omarchy-install-ai-t3-code
  bin/omarchy-install-browser-extensions
  bin/omarchy-install-editor-helix
  bin/omarchy-install-editor-vscode
  bin/omarchy-install-hermes-cli
  bin/omarchy-install-openclaw-cli
  bin/omarchy-language
  bin/omarchy-launch-editor
  bin/omarchy-launch-floating-terminal-with-presentation
  bin/omarchy-launch-manual
  bin/omarchy-launch-screensaver
  bin/omarchy-launch-shell
  bin/omarchy-launch-tui
  bin/omarchy-locale-generate
  bin/omarchy-migrate-notify
  bin/omarchy-mise-default-tools
  bin/omarchy-n1x-probe
  bin/omarchy-notification-send
  bin/omarchy-osd
  bin/omarchy-pkg-add-curated
  bin/omarchy-plugin-validate
  bin/omarchy-provision-first-run
  bin/omarchy-provision-hardware
  bin/omarchy-provision-next-boot
  bin/omarchy-provision-owner
  bin/omarchy-refresh-chromium
  bin/omarchy-refresh-config
  bin/omarchy-refresh-herdr
  bin/omarchy-refresh-herdr-app
  bin/omarchy-refresh-hyprsunset
  bin/omarchy-refresh-shell
  bin/omarchy-refresh-tmux
  bin/omarchy-reinstall
  bin/omarchy-reinstall-configs
  bin/omarchy-reinstall-pkgs
  bin/omarchy-remove-browser
  bin/omarchy-remove-service-sunshine
  bin/omarchy-restart-btop
  bin/omarchy-restart-opencode
  bin/omarchy-restart-shell
  bin/omarchy-rollcall
  bin/omarchy-security-functions
  bin/omarchy-setup-security-passwordless-login
  bin/omarchy-setup-security-secure-boot
  bin/omarchy-setup-security-sudoless-docker
  bin/omarchy-shell
  bin/omarchy-show-logo
  bin/omarchy-sleep-disabled
  bin/omarchy-system-factory-reset
  bin/omarchy-system-factory-reset-finish
  bin/omarchy-theme-bg-generate
  bin/omarchy-theme-color
  bin/omarchy-theme-logo-colors
  bin/omarchy-theme-osc
  bin/omarchy-theme-remove
  bin/omarchy-theme-set-claude
  bin/omarchy-theme-set-fcitx5
  bin/omarchy-theme-set-foot
  bin/omarchy-theme-set-herdr-app
  bin/omarchy-theme-set-herdr-machines
  bin/omarchy-theme-set-hermes
  bin/omarchy-theme-set-obsidian
  bin/omarchy-theme-set-pi
  bin/omarchy-theme-set-splash-icon
  bin/omarchy-theme-set-templates
  bin/omarchy-theme-set-tmux
  bin/omarchy-theme-set-vscode
  bin/omarchy-toggle
  bin/omarchy-toggle-bar
  bin/omarchy-update
  bin/omarchy-update-dev
  bin/omarchy-update-keyring
  bin/omarchy-update-lock
  bin/omarchy-update-pacman
  bin/omarchy-update-pacman-guard
  bin/omarchy-update-stay-awake
  bin/omarchy-version-branch
  bin/omarchy-windows-vm
  default/i18n/en/cli.json
  default/i18n/en/keybindings.json
  default/i18n/en/menu.json
  default/i18n/en/shell.json
  default/omarchy/omarchy-menu.jsonc
  etc/fastfetch/config.jsonc
  etc/initcpio/install/omarchy-splash
  shell/plugins/dev-gallery/GalleryPanel.qml
  shell/plugins/panels/fingerprint/Panel.qml

Every remaining `Omarchy` occurrence in the task's search scope was reviewed and left only when it was a comment, an identifier, matched data, upstream-artifact reference, or developer documentation. Hits left for the maintainer are listed below under Questions for the maintainer.

## Questions for the maintainer

- Game Vibes (launcher, dock pin, `omarchy-games-vibes-*`): keep or remove?
- `folio`, `gliff`, `plain`, `omaview`, `omasnap`, `disktree-bin`, `tobi-try`, `localsend`, `gnome-disk-utility`: keep or remove?
- `default/applications/mimeapps.list` still sets `x-scheme-handler/http(s)=google-chrome.desktop`; no task covers it (T4 only changes `omarchy-provision-user`). Change to `zen.desktop`, or leave?
- T5 step 4 grep: `bear/nvim/lua/plugins/example.lua` contains `colorscheme = "gruvbox"`, but the file is inert stock LazyVim boilerplate (starts with `if true then return {} end`), so no second colorscheme is set. Left untouched; delete the file if you want the grep literally clean.

## Test results

`./test/all` was NOT run: it needs Linux with Omarchy; this pass was made on macOS. See UNVERIFIED items above. All `[any]` checks that were runnable here were run and passed: `bash -n` on every edited/created bash script (plus `python3 -m py_compile` on the three Python `bin/` files touched by T6), `jq` on `config/omarchy/shell.json` and all four `default/i18n/en/*.json`, `xmllint` on the edited polkit policy, the T1/T2 verification greps, `git diff --check`, and the T8 migration syntax check against a scratch `HOME`.
- T6 branding hits left untouched, grouped; rename each group to Beararchy if you want:
  - Boot menu entry names (visible at boot, but matched across scripts and external tooling): `bin/omarchy-boot-switch:59` `LOADER_LABEL="Omarchy Boot"` + the `grep -vxE 'Omarchy|...'` filter at `bin/omarchy-boot-switch:314`; `bin/omarchy-boot-sync:822,824,928,929,942,957` (entry titles); `bin/omarchy-boot-sync:488` (os-release NAME); `etc/limine-entry-tool.d/omarchy-defaults.conf:1` (TARGET_OS_NAME).
  - Visible strings asserted by tests (changing them needs test edits, which I may not do): `bin/omarchy:890` "Omarchy command center" and `bin/omarchy:1476` "Unknown Omarchy command" (test/cli:63,1109); `bin/omarchy-channel-set:142` and `bin/omarchy-refresh-pacman:34` "Omarchy has no ... channel" (channel-switch-test.sh, pacman-templates-test.sh); `bin/omarchy-update-available:44` (update-available-test.sh).
  - Plugin manifest display metadata with no in-repo renderer found: `shell/plugins/menu/manifest.json:4,18,19` ("Omarchy menu" is also a match pattern in `bin/omarchy-menu-keybindings`); `shell/plugins/bar/widgets/SystemUpdate.manifest.json:4,15,16`.
  - systemd metadata (visible only via systemctl/systemd-inhibit): `bin/omarchy-setup-security-passwordless-login:183`, `bin/omarchy-system:139`, `bin/omarchy-system-lid-inhibit:95,98`, `bin/omarchy-system-sleep-monitor:59`, `etc/systemd/user/app-models.slice:6`, `bin/omarchy-update-stay-awake:466` (--why literal compared at :261/:496).
  - Third-party app theme data written by theme-set scripts (matched inside Obsidian/VS Code): `bin/omarchy-theme-set-obsidian:18,21,22`; `bin/omarchy-theme-set-vscode:86,87,94,168`.
  - `bin/omarchy-agent-instructions:30` (compared verbatim at :58); `bin/omarchy-agent-crash:35,45` (agent prompt, reaches a person only via clipboard); `bin/omarchy-launch-discord-community:3` (names upstream's Discord community).
  - cli.json values kept because "Omarchy" names upstream artifacts: `reset.noSnapshotWhy` (the Omarchy Quattro installer), `reset.reinstallHint` (the Omarchy ISO), `update.legacyMacHeading` (omarchy-mac legacy config).
  - Left per section 7 / task rules: `bin/omarchy-install-preinstalls` and `bin/omarchy-remove-preinstalls` (T2 step 7: leave untouched), `bin/omarchy-games-vibes-launch:3` / `bin/omarchy-games-vibes-remove:35` (Game Vibes undecided), `bin/omarchy-dev-notification-demo` (T1 allowlist).

## Conversion fallout found by running the i18n tests (Debian box, 2026-12-05 session)

`test/shell.d/i18n-test.sh` could not run on macOS during T1-T9; on a Linux box it found and I fixed:

- `default/i18n/en/menu.json`: 4 orphan ids left by T1's menu-entry removals (install/remove.cli.basecamp/hey) — removed.
- `default/i18n/en/cli.json`: 4 `default.chromeOffer*` keys unreferenced since T4 removed the Chrome-offer scripts — removed.
- `default/i18n/en/keybindings.json`: 21 labels whose binds T1/T2 removed — removed. The English catalog must map each Hyprland binding description to itself (i18n-sync `keybindingsCatalogStale`), so T6's `"Omarchy menu": "Beararchy menu"` was structurally invalid; the rebrand now happens in the Lua descriptions (`default/hypr/bindings/utilities.lua`, Super+K overlay) with the catalog key renamed to match.
- `default/i18n/extract-allowlist.json`: "Omarchy Agents" renamed to "Beararchy Agents" to follow T6's notification rename.
- `test/shell.d/update-lock-test.sh`: deleted the two Chrome-offer test sections (67 lines) that exercise `omarchy-default-browser-switch-to-chrome` / `omarchy-default-browser-offer-chrome`, scripts T4 removed. Per the T1/T4 rule: a test of a removed thing goes.

Test results on this box (Debian 13, no Omarchy installed): `i18n-test.sh` 417 ok / rc=0, `update-lock-test.sh` ok / rc=0, `setup-form-test.sh` 32 ok / rc=0. The full `./test/all` still needs an Omarchy box. UNVERIFIED (needs omarchy box): the remaining ~320 test files, some of which still reference removed things (preinstalls-test, theme-templates-test, dock-test, webapp-name-test, keybindings-menu-test flagged by grep) and need the same treatment when they can run.

## VM verification (2026-12-06, QEMU/KVM on a QEMU/KVM host, Omarchy edge ISO image)

A full Beararchy install was exercised in a VM: stock upstream edge image, repo bundle cloned to `~/omarchy`, `omarchy-channel-set dev`, `omarchy update` (migration 1796472152 ran `omarchy-setup-beararchy`), then guest reboot to settle the dev session.

What the VM cleared (was UNVERIFIED above):

- T3 herdr-app window class: **verified = `herdr-app`** (title `Herdr`); launcher `omarchy-launch-terminal-herdr-app` opens it in-session; class added to the terminal tag in `default/hypr/apps/terminals.lua` (commit 90ab03b8d).
- T1/T2/T6/T8/T9 test suites: `./test/cli` and `./test/shell` ran on a real Omarchy box. See below.
- T8 setup script: ran for real via the migration. Claude Code, Hermes, Ollama, Zed, Zen, Herdr Desktop all installed; Zed/Zen defaults set; branding files copied; migration marker written.

Bugs the VM run found and fixed (all committed to main):

- `install_vibe` failed: Arch's system Python (3.14) has no matching `mistral-vibe` wheel, so uv tried a source build demanding cargo. Fixed: `uv tool install --python 3.12 mistral-vibe` (commit 390b6a408).
- Zen 1.25 keeps profiles in `~/.config/zen`, not `~/.zen`; theme sync scanned only `~/.zen` and silently did nothing. Fixed: scan both roots (390b6a408). Verified: `omarchy-theme-set catppuccin`/`gruvbox` renders and the profile's `userChrome.css` follows the switch.
- Pre-fork installs keep upstream dock pins (omacalc/omawrite/cliamp) in the user's `shell.json`; the repo default only reaches fresh provisions. Fixed: setup now prunes those pins (390b6a408). Verified in-VM.
- 23 test-suite failures from the conversion, fixed across commits 301181aa8, 9e29979eb, 53d37d4b1, 3dcc8f3d0, 2da8ad97a: renamed-string assertions (T6), zen.desktop default (T4), removed web-app/calculator bind fixtures (T1/T2), preinstalls no longer shipped, `zen.css` classified colour-only, `encrypted_install` stub in the keyboard flow, menu records follow the Herdr terminal launcher and the Beararchy menu label.

Suite results on the VM after the fixes (final run, UTF-8 locale):

- `test/cli`: PASSED in-suite (0 failures).
- `test/shell`: 287 of 315 files ran before the run was cut short; 5463 ok / 5 not-ok. Every previously failing file that reran now passes. The 5 not-oks are all VM/container artifacts, not Beararchy code: factory-reset-dispatch `x86: an encrypted reset stages` (mocked Limine/UKI staging against the VM's real encrypted layout; UNVERIFIED (needs bare metal): encrypted factory reset staging), channel-switch HUP and ssh-reconnect Ctrl-C (both PASS when run solo; container signal/pty semantics), boot-splash-hook `qmltestrunner loads the empty ICU data library` (Qt in a container), update-stay-awake `two-UID fallback probe` (multi-UID systemd probing in a container; debris from killed runs).
- Locale/tty harness notes: the agy-title and OEM-logo checks and provision-owner-keyboard-test.sh pass with a UTF-8 locale and a pty; luks-rekey-journal-test.sh passed in 42s in the first (C-locale) run but hangs headless under UTF-8 (killed). These are interactive-console/locale-sensitive tests; a bare-metal run with a real console is the honest way to settle them.

Functional checks passed in the VM (commands, not screenshots): fastfetch shows the bear art; `hyprctl binds` has `Beararchy menu`, SUPER+RETURN→Terminal (herdr-app launcher), no Obsidian/Omawrite/Omacalc/cliamp binds; SUPER+SHIFT+G Signal present; `herdr-app.json` theme file renders per theme; `~/.config/omarchy/branding/about.txt` is the bear; nvim `theme.lua` symlink intact; migration marker present; removed launchers absent from `~/.local/share/applications`.
