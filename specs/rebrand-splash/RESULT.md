# Rebrand leftovers — result

Branch `vibe-rebrand-splash` (this worktree). No pushes, no merges; the commit is on this branch only. Baseline for "pre-existing" comparisons: a `git worktree` at HEAD (`9569c68ea`, the pre-change tree) with identical environment.

## What changed

### The wordmark on the boot splash, login screen and disk-unlock screen

`default/splash/ui/Logo.qml` drew the OMARCHY wordmark as a hardcoded SVG path (viewBox 1215x285). Replaced with the Beararchy wordmark path from `site/wordmark.svg` (viewBox 1060x140, 106x14 pixel grid — the same wordmark `site/wordmark-bitmap.js` and `logo.txt` carry). The five-band accent shading, the band lightness/saturation curve, and the OddEvenFill + Repeater band structure are kept; only the path, the grid mapping (14 rows instead of 19) and the geometry constants changed.

- `default/splash/ui/Logo.qml` — new `wordmarkPath`, `width: 1060`, `height: 140`, band rows `0..2/3..4/5..7/8..9/10..13`, scale `/1060`, `/140`.
- `default/splash/ui/Splash.qml` — logo sizing `Math.min(1060, parent.width - 80)`, `height: width * 14 / 106`.
- `shell/startup-cover.qml` — same two sizing lines (it loads the same `Logo.qml`).
- `default/plymouth/logo.png` — regenerated: BEARARCHY wordmark, 800x106 RGBA, the five band colors of the house theme's accent (`#7fcf8e` through the same curve: `#ceedd4 #a5ddb0 #7fcf8e #4e8f5a #314e36`), transparent background. The old 800x188 OMARCHY image is gone.
- `default/plymouth/omarchy.plymouth` — `Name=Beararchy`, `Description=Beararchy splash screen.` (`Theme=omarchy`, ImageDir/ScriptFile paths unchanged — internal ids.)

Note: there is no `omarchy-splashd` in this repo; the splash is `etc/initcpio/hooks/omarchy-splash` + the Quickshell UI in `default/splash/`, all covered above. `logo.txt` itself was already the Beararchy wordmark (T7), and every consumer of it (`omarchy-show-logo`, `omarchy-branding-screensaver`, `omarchy-provision-owner`, `omarchy-setup-beararchy`) is branding-neutral; nothing to fix there. The welcome notification and About/fastfetch screens were already Beararchy (T6); verified, nothing to fix.

### First-boot tagline

- `bin/omarchy-provision-owner` — console greeter tagline default `"Beautiful, Fun & Agentic Linux by DHH"` → `"Beautiful, Fun & Agentic Linux"` (OEM override via `OMARCHY_OEM_TAGLINE` unchanged).

### Stale CLI wording (`default/i18n/en/cli.json`)

- `reset.reinstallHint`: "Reinstall from the Omarchy ISO" → "Reinstall from the Beararchy ISO" (the ISO is Beararchy's now).
- `reset.noSnapshotWhy`: "the Omarchy Quattro installer takes" → "the installer takes" (the sentence still explains the Quattro upgrade case).
- `update.legacyMacHeading`: "Legacy Omarchy Mac configuration detected:" → "Legacy Mac configuration detected:" (the following lines still name the actual `[omarchy-aarch64]` repo keys, which are internal ids and stay).

### Menu titles, help text, `omarchy:summary` lines

Product references changed Omarchy → Beararchy in (one line each): `bin/omarchy` (help header "Beararchy command center", "Unknown Beararchy command"), summaries of `omarchy-done`, `omarchy-migrate`, `omarchy-provision-user`, `omarchy-dev-add-migration`, `omarchy-mise-install` (dropped the brand: "an older release left…"), `omarchy-menu`, `omarchy-theme-set-pi` ("the generated Pi theme"), `omarchy-install-terminal`, `omarchy-dev-link`, `omarchy-shell`, `omarchy-dev-font` ("the icon font"), `omarchy-state`, `omarchy-version` ("Print the installed Beararchy version"), `omarchy-camera-relay`, `omarchy-theme-set-t3code`, `omarchy-launch-floating-terminal-with-presentation` ("the presentation wrapper"), `omarchy-update-available` (+ its "Beararchy is up to date" message), `omarchy-plugin-clone`, `omarchy-refresh-pacman` (summary neutralized: "the default of using its dedicated mirrors"; error → "Beararchy has no … channel"), `omarchy-refresh-dock`, `omarchy-reinstall-configs`, `omarchy-install-editor-zed`, `omarchy-install-editor-emacs`, `omarchy-theme-set`, `omarchy-channel-set`, `omarchy-channel-current`, `omarchy-remove-service-sunshine`, `omarchy-theme-bg-switcher`, `omarchy-theme-switcher`, `omarchy-refresh-hyprland`, `omarchy-openclaw-onboard`, `omarchy-version-channel` (dropped the brand), `omarchy-agent-instructions` (the header written into `~/.agents/AGENTS.md`: "Beararchy links this file…"), `omarchy-agent-crash` ("A process crashed on this Beararchy machine"), `shell/services/PluginRegistry.qml` ("reserved for first-party Beararchy plugins").

Plugin manifests (display strings only; `id` and `author` stay): `shell/plugins/menu/manifest.json`, `shell/plugins/bar/widgets/SystemUpdate.manifest.json`.

Bug fix found on the way: `bin/omarchy-menu-keybindings` still prioritized the row matching `/Omarchy menu/`, but the binding was renamed "Beararchy menu" during the conversion — the menu row had silently lost its priority-1 spot. Now matches `/Beararchy menu/`.

### Boot menu (visible at every boot)

- `bin/omarchy-boot-switch` — `LOADER_LABEL="Beararchy Boot"`; the Limine entry filter now excludes both `Omarchy` and `Beararchy` (existing installs keep `+Omarchy` entries until regenerated).
- `bin/omarchy-boot-sync` — os-release `NAME="Beararchy"` (ID/IMAGE_ID stay), entry titles "Beararchy (previous)", "Beararchy (previous — %s)", `pretty=Beararchy` / "Beararchy ($pkgbase)", "Tiny Beararchy", "Beararchy (restored)"; matching comments updated.
- `etc/limine-entry-tool.d/omarchy-defaults.conf` — `TARGET_OS_NAME="Beararchy"` (new Limine entries are `+Beararchy`).
- `default/limine/limine.conf` — `interface_branding: Beararchy Bootloader` (shown on Limine's screen).
- `bin/omarchy-provision-owner` — the first-boot limine rewrite recognizes both `/+Omarchy` (existing machines) and `/+Beararchy` (new installs).
- `bin/omarchy-system-tiny` — comment only.

### systemd metadata (visible via systemctl / systemd-inhibit)

`omarchy-setup-security-passwordless-login` unit Description; `--who=Beararchy` in `omarchy-system`, `omarchy-system-lid-inhibit` (+ unit description "Beararchy clamshell lid inhibitor"), `omarchy-system-sleep-monitor`; `Description=Beararchy Local AI Models Slice` in `etc/systemd/user/app-models.slice`; `--why="Beararchy update in progress [$token]"` in `omarchy-update-stay-awake` (the matcher at :261 and the child argv marker updated with it).

### Third-party app theme display names

- `bin/omarchy-theme-set-obsidian` — manifest `"name": "Beararchy"`, description "...current Beararchy system theme…". Folder path and `author`/`authorUrl` (upstream credit) unchanged; existing vaults keep their old manifest until recreated.
- `bin/omarchy-theme-set-vscode` — generated extension `displayName`/`description`/theme `label` = Beararchy, and the `workbench.colorTheme` fallback matches the new label (they must agree or VS Code ignores the setting). Extension id `omarchy-theme` and theme file path unchanged.

### README

- The stale claim "(The Beararchy ISO … still installs stock Omarchy.)" → "The Beararchy ISO carries the Beararchy runtime and applies setup at first login." Upstream credit sentence, omarchy.org links, the manual section and the License line are untouched.

### Test expectations updated (they assert strings the spec required changing)

`test/cli` (help header, unknown-command message), `test/shell.d/channel-switch-test.sh`, `pacman-templates-test.sh`, `update-available-test.sh`, `update-stay-awake-security-test.sh` (fake inhibit process argv), `boot-sync-test.sh` (entry-title order; note `cut -c1-12` truncates "Tiny Beararchy" to "Tiny Beararc"), `theme-set-splash-test.sh` (band sample x=15 → x=7: the old x hit the O's 3-cell stem, the B's stem is 2 cells wide at the new scale). Nothing else in the tests was touched; the band-color assertions are unchanged.

## Commands run, with real results

Wordmark verification (the path rasterized onto its 106x14 grid — printed as proof it reads BEARARCHY and matches `BA_WORDMARK` bit-for-bit):

```
$ python3 (rasterize site/wordmark.svg path onto 106x14, compare with site/wordmark-bitmap.js)
path matches bitmap: True
########....##########....######....########......######....########......########..##......##..##......##
##......##..##..........##......##..##......##..##......##..##......##..##..........##......##..##......##
...
########....##########..##......##..##......##..##......##..##......##....########..##......##......##....
```

New plymouth logo.png (ASCII proof of the actual shipped file):

```
$ magick identify default/plymouth/logo.png
default/plymouth/logo.png PNG 800x106 800x106+0+0 8-bit sRGB 3361B 0.000u 0:00.000
$ (alpha-threshold render at 106x14)
########....##########....######....########......######....########......########..##......##..##......##   <- BEARARCHY, 5 bands
```

Band colors match the runtime curve (house theme accent `#7fcf8e`):

```
$ python3 bin/omarchy-theme-logo-colors 7fcf8e
#ceedd4 #ceedd4 #ceedd4 #ceedd4 #a5ddb0 #a5ddb0 #7fcf8e #7fcf8e #7fcf8e #4e8f5a #4e8f5a #314e36 #314e36 #314e36 #314e36
```

i18n extraction stays clean (covers the en/cli.json edits):

```
$ python3 scripts/i18n-sync.py extract-scan | jq -c '.candidates'
[]
$ python3 scripts/i18n-sync.py extract-scan | jq -c '.keybindingsCatalogStale'
false
```

Syntax/validity:

```
$ bash -n (every modified bin/ script and test)      -> no output, all pass
$ jq . default/i18n/en/cli.json shell/plugins/menu/manifest.json \
      shell/plugins/bar/widgets/SystemUpdate.manifest.json config/omarchy/shell.json   -> all parse
$ git diff --check                                   -> clean
```

Changed strings render for real:

```
$ omarchy frobnicate
Unknown Beararchy command: omarchy frobnicate
Run 'omarchy commands --all' to discover available commands.
$ omarchy i18n reset.reinstallHint
Reinstall from the Beararchy ISO to make this machine resettable.
$ printf 'SUPER + SPACE → Beararchy menu<TAB>lua…' | awk (prioritize_entries matcher)
1 SUPER + SPACE → Beararchy menu
```

### Test results (this box: Debian 13, mawk, no Qt, no pacman/lua/visudo/logind-session)

`bash test/cli` — same behavior before and after (spec: "still behaves as before for the touched areas"):

```
my tree:     4x ok, "not ok - commands lists documented commands", suite halts there
baseline:    4x ok, "not ok - commands lists documented commands", suite halts there (identical)
```

The halt is environmental: this box has mawk, and `omarchy commands`'s awk needs gawk; with a busybox-awk PATH shim both trees still stop at the same assertion with byte-identical output (the commands listing enumerates nothing without Arch tooling). "main help renders" — which asserts the new "Beararchy command center" — passes in my tree; "Unknown Beararchy command" is asserted past the halt point, so it was verified by running the command directly (above).

Shell tests covering touched files (mine rc / result, then baseline where it differs):

| Test | Mine | Baseline |
|---|---|---|
| theme-set-splash | rc=0 pass (QML band check SKIPPED: no qmltestrunner; icon PNG checks pass) | same skip |
| boot-sync | rc=0, 44 ok | rc=0 |
| i18n | rc=0 pass | — |
| update-available | rc=0, 9 ok | — |
| update-stay-awake-security | rc=0, 15 ok | — |
| channel-test | rc=0, 40 ok | — |
| channel-switch | rc=1 "not ok - stable failed" | identical failure (needs pacman) |
| pacman-templates | rc=1 "required command is available: pacman-conf" | identical (no pacman-conf on Debian) |
| keybindings-menu | rc=1 "required command is available: lua" | identical (no lua) |
| boot-switch-revert | rc=0, 30 ok | — |
| factory-reset-limine / factory-reset-systemd-boot | rc=0 (17 / 12 ok) | — |
| boot-splash-hook / session / answer / hold / layouts / password | all rc=0 (6/16/1/7/15/1 ok) | — |
| setup-form | rc=0, 32 ok | — |
| provision-owner-regdom | rc=0, 8 ok | — |
| provision-owner-keyboard | rc=1, 33 ok + 1 not-ok ("a console given the dots draws the OEM's logo") | identical (known pre-existing, TODO lists it) |
| provision-user | rc=1 "omarchy-provision-user finishes" | identical |
| vscode-theme | rc=0, 7 ok | — |
| menu-plugin / plugin-registry-contract | rc=0 (menu-plugin runs silent in both) | same |
| lid-inhibit | rc=1, 28 ok + 1 not-ok (logind external-active) | identical |
| sleep-monitor / lid-close | rc=0 | — |
| mise-install / crash-capture / camera-tuning | rc=0 (4 / 32 / 1 ok) | — |
| dock / menu-images / menu-guards / tray-menu | rc=0 (86 / 16 / 27 / 1 ok) | — |
| agent-account-copy / default-agent | rc=0 (6 / 56 ok) | — |
| runtime-smoke / desktop-entry-launch / security-entrypoint-symlink | rc=0 | — |
| boot-initcpio-sync / boot-rebuild / browser-policy-dir | rc=0 (11 / 12 / 29 ok) | — |
| dev-link | rc=1 (visudo missing) | identical |
| menu-test | rc=1 (node TypeError in MenuModel.searchScore, same trace) | identical |
| theme-templates | rc=1 (render diff, identical) | identical |

Pre-existing failures (identical on the clean checkout, all environmental or known): channel-switch, pacman-templates, keybindings-menu, dev-link, lid-inhibit (logind probe), menu-test (node crash), theme-templates, provision-user, provision-owner-keyboard (TODO already lists it), and test/cli's halt at the commands listing.

## Remaining Omarchy|OMARCHY in user-visible files — grep listing with justification

Every remaining hit a user can see, with its reason (grep run after all edits):

```
README.md:3    "fork of [Omarchy](https://omarchy.org), the Arch + Hyprland distribution by DHH (upstream: omacom/omarchy, MIT)"
README.md:11   "## The Omarchy Manual"        — upstream link/credit: names the upstream project this fork credits (spec: keep the credit)
README.md:15,31,75  manual/ links             — upstream docs: manual/ is frozen upstream content (AGENTS §3/§7), the heading names it
README.md:81   "Omarchy is released under the MIT License" — License/credits (spec exception)
README.md:3    "Install it on top of an Omarchy system" — factual: the upgrade path starts from an installed Omarchy (upstream reference)
bin/beararchy-upstream-sync:3  "Fetch upstream Omarchy, …" — upstream reference (names what it fetches)
bin/omarchy-upgrade-to-quattro:3  — upstream legacy upgrade tool; frozen per AGENTS task greps (§3 excludes bin/omarchy-upgrade-to-quattro)
bin/omarchy-install-preinstalls:3,7 / bin/omarchy-remove-preinstalls:3,6 — frozen untouched per AGENTS §2 T2 step 7 / §7 (restore/remove list itself is the undecided bloat)
bin/omarchy-games-vibes-launch:3 / bin/omarchy-games-vibes-remove:35 — Game Vibes undecided, frozen per AGENTS §7
bin/omarchy-launch-discord-community:3  "Open the Omarchy Discord community" — upstream community link (upstream reference)
bin/omarchy-setup-beararchy-nvim:3  "…with Omarchy theme sync" — hidden script; the theme-sync mechanism is the internal Omarchy state dir (~/.local/state/omarchy/current/theme); file text specified verbatim by AGENTS T8
bin/omarchy-agent-crash:45  "worth reporting upstream to Omarchy" — upstream reference (crashes in upstream packages are reportable there)
bin/omarchy-theme-set-obsidian: "author": "Omarchy", "authorUrl": "https://omarchy.org" — credit fields for the theme CSS (display name is now Beararchy)
shell/plugins/menu/manifest.json:6 / shell/plugins/bar/widgets/SystemUpdate.manifest.json:6  "author": "Omarchy" — author credit
bin/omarchy-boot-switch:389,901  "# Omarchy boot images (omarchy-boot-switch)" — internal marker written to /etc/fstab and matched by its own cleanup sed (write/remove pair; changing it orphans the marker on existing machines)
default/plymouth/omarchy.script:1  "# Omarchy Plymouth Theme Script" — comment, not rendered
etc/plymouth/plymouthd.conf  Theme=omarchy — internal theme id (directory /usr/share/plymouth/themes/omarchy)
default/i18n/<lang>/ (all non-English) — frozen per AGENTS §3 "leave them alone"; a translation pass is §7 deferred work
default/fonts/omarchy/README.md, omarchy.ttf — frozen per AGENTS §7
manual/ — frozen per AGENTS §3/§7
default/agents/skills/*/SKILL.md — agent-facing docs, not rendered to users
```

Plus two deliberate non-text leftovers: the maze glyph on the shutdown icon (`bin/omarchy-theme-set-splash-icon` MASK — the upstream mark, spells nothing, deferred as glyph design work per AGENTS §7) and every command name / path / env var / app id / package name / URL containing `omarchy` (internal identifiers, AGENTS §3).

## Unverified (needs an Omarchy/Qt box; not run here)

- `theme-set-splash-test.sh`'s QML five-band check on the new `Logo.qml` — qmltestrunner is not installed on this box, so it SKIPPED; the geometry change is verified numerically (band rows/heights recomputed; sample points land inside the B's stem and inside each band) but not by Qt rendering.
- The splash/greeter/startup-cover on a live Hyprland session, the plymouth theme at a real boot, and the boot-menu titles on a real ESP — need bare metal.
- `./test/all` — not run (needs Omarchy); the targeted suite above is what ran.

## Open questions

- Non-English catalogs still carry Omarchy-branded values (frozen per AGENTS); one translation pass would finish the goal for non-English users.
- The Limine `+Omarchy` entries on already-installed machines keep their old visible name until `omarchy-refresh-limine`/the entry tool regenerates them; both names are matched where it matters (`omarchy-boot-switch` filter, provision-owner rewrite).
- Whether the maintainer wants the fstab marker comment and the `setup-beararchy-nvim` summary reworded too — both left as internal/matched strings.
