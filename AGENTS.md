# Beararchy: agent instructions

Beararchy is a fork of Omarchy 4 (`omacom/omarchy`, branch `quattro`, imported at commit `45d2137`, 2026-12-05). It is Omarchy with the bloat removed, the web apps gone, the Basecamp/HEY tie-ins gone, the maintainer's own Neovim config merged in (theme sync intact), a different default toolset, and the name `Beararchy` plus a bear in place of the maze icon.

You are probably a small or cheap model. That is fine. This file is written so you can follow it mechanically. Do exactly what it says, in order. Do not be clever.

Upstream's own code conventions live in `agents/UPSTREAM-AGENTS.md` (the original `AGENTS.md`, moved). Read it before writing any new bash or Lua. Its style rules apply to everything you write.

## 0. Rules (read all of them)

1. Work through the tasks in section 4 in order, one at a time. Finish one fully (edit, check, commit, tick `BEARARCHY-PROGRESS.md`) before opening the next.
2. Make the smallest change that does the task. No refactors, no reformatting, no renaming, no "while I'm here" fixes.
3. If a file, command, or line this document names does not exist, STOP. Write `BLOCKED: <task id>: <what is missing>` in `BEARARCHY-PROGRESS.md`, commit it, and end your turn. Do not guess a replacement.
4. If a check fails and you cannot fix it by re-reading the task, STOP and write `BLOCKED` the same way. Never delete a test to make it pass. Never edit a test to expect different behavior unless the task says to.
5. Tasks 1 to 7 are FILE EDITS ONLY. Do not run `sudo`, `pacman`, `omarchy-pkg-add`, `omarchy-pkg-drop`, `omarchy-channel-set`, `omarchy-install-*` or `omarchy-default-*` while doing them. Only task 8 writes a script that does those things, and you still do not run it (it is run by the maintainer, section 5).
6. Git: commit directly on `main`, one commit per task, message `beararchy: <task id> <short description>`. Never force-push. Never rewrite history. Never push to the `upstream` remote (it is read-only). `git push origin main` after each commit is allowed.
7. Never put secrets, tokens or passwords anywhere.
8. Items in section 7 are UNDECIDED. Do not touch them. Do not "decide" them. Anything you are unsure is bloat goes in section 7 of `BEARARCHY-PROGRESS.md` under `Questions for the maintainer`, untouched.
9. You may be on macOS (no Omarchy installed) or on an Omarchy box. Checks marked `[any]` run anywhere. Checks marked `[omarchy]` need an Omarchy machine; on macOS skip them and write `UNVERIFIED (needs omarchy box): <check>` in the progress file instead of claiming they passed.
10. Report facts. If something was not run, say it was not run.

## 1. What you need to know about this codebase (so you do not guess)

- Omarchy 4 is package-backed. The installed system gets `/usr/share/omarchy` from pacman packages (`omarchy`, `omarchy-settings`, `omarchy-nvim`, `omazed`, themes, etc.) built from a repo at `https://pkgs.omarchy.org`. That package source is NOT in this git repo. This git repo is the source tree that those packages are built from, and it is also what the "dev channel" runs directly.
- Beararchy runs through the dev channel: `omarchy-channel-set dev` links the machine to a checkout in `~/omarchy` (`$OMARCHY_PATH` becomes that checkout). `omarchy update` then runs `git pull --ff-only` in that checkout (`bin/omarchy-update-dev`), then pacman, then pending migrations from `migrations/`. So: editing this repo and pushing `main` is how an update ships.
- Editing `install/omarchy-base.packages` only affects ISO builds and `omarchy-reinstall-pkgs`. It does NOT remove packages from an installed machine. Removal on a real machine happens in the migration/setup script (task 8).
- Migrations (`migrations/<unix-timestamp>.sh`) run once per user, in order, during `omarchy update`. They must be idempotent. Rules: `agents/skills/migrations.md`.
- Every `bin/omarchy-*` script must start with `#!/bin/bash` and a `# omarchy:summary=<one line>` comment. `./test/cli` fails otherwise.
- Themes: each theme is `themes/<name>/colors.toml`. `omarchy-theme-set <name>` renders `default/themed/*.tpl` into `~/.local/state/omarchy/current/theme/`. DO NOT touch `themes/`, `default/themed/`, `bin/omarchy-theme-*`. Theme syncing must keep working exactly as upstream.
- Nvim theme sync works like this (verified from the `omarchy-nvim` 2026.9.21-6 package): `~/.config/nvim/lua/plugins/theme.lua` is a symlink to `~/.local/state/omarchy/current/theme/neovim.lua`, and `lua/plugins/omarchy-theme-hotreload.lua` reloads the colorscheme live when it changes. Both are already placed in `bear/nvim/` by the repo owner.
- Herdr Desktop (`~/.local/bin/herdr-app`) is installed by Herdr's own installer through `bin/omarchy-install-ai-herdr`, not by a package. Zen (`zen-browser-bin`) is an AUR package. Neither can be in `install/omarchy-base.packages` (that list is pacman repos only). They are installed by the setup script.
- Tests: `./test/cli`, `./test/shell`, `./test/all`. They need Linux with Omarchy. On macOS use `bash -n <file>` for scripts and `git diff --check`.

## 2. Final decisions (do not relitigate)

| Topic | Decision |
|---|---|
| Name | Visible branding `Omarchy` becomes `Beararchy`. Internal identifiers stay `omarchy` (section 3). |
| Web apps | All preinstalled web-app launchers removed. The web-app machinery (`omarchy-webapp-install`, `omarchy-launch-webapp`, ...) stays so the maintainer can add his own later. |
| Basecamp / HEY | Removed: launchers, CLIs, install menu entries, mailto handler, bindings. |
| Preinstalls | The whole `omarchy-remove-preinstalls` list is removed: `aether cliamp libreoffice-fresh pinta obsidian omacut monologue omacalc omawrite hype signed fantasi flowtunes`. Nothing from that list is kept. |
| Browser | Zen is the default. `google-chrome` is removed from the base package list. |
| Encryption | Off by default. Every installer path (interactive, deferred, OEM) offers LUKS as a question; presets answer it with `encrypt: yes\|no`. Hibernation works on unencrypted swap with no changes. |
| Sign-in | A choice. Interactive installs answer at install time; a deferred install's owner answers in first-boot OOBE (setup form). Encrypted installs keep standing autologin, as upstream: the LUKS prompt is the auth boundary. |
| Editor | Zed (`omarchy-default-editor zed`). Neovim stays installed and is the terminal editor. |
| Terminal | Herdr Desktop app is what `SUPER + RETURN` opens. `foot` stays the `xdg-terminal-exec` default (see task 3 for why). The upstream `omarchy-default-terminal` is not modified. |
| AI tools preinstalled | Claude Code CLI, Mistral Vibe CLI (`vibe`), Hermes (desktop app AND `hermes` CLI), Ollama. |
| Kept as-is (the maintainer said keep or did not flag) | Docker and Podman and DB libs and ruby/dotnet, fcitx5 and CJK fonts, `superwhisper-bin`, `pi-coding-agent`, `playwright-cli`. |
| Neovim | the maintainer's config in `bear/nvim/` replaces `omarchy-nvim`'s config. Theme sync files are included. |
| Logo | `icon.txt` (the maze) is replaced by `branding/bear.txt`. `logo.txt` (the wordmark) becomes `Beararchy`. |

## 3. Rename policy (this is the part models get wrong)

Change ONLY text a human reads on screen: UI labels, menu text, notifications, About/fastfetch text, README title, greeter text.

NEVER change any of these, even though they contain "omarchy":
- command names (`omarchy-*`, `omarchy ...`), script file names
- env vars (`OMARCHY_PATH`, `OMARCHY_*`)
- paths (`/usr/share/omarchy`, `~/.config/omarchy`, `~/.local/state/omarchy`, `/etc/omarchy*`)
- package names (`omarchy`, `omarchy-nvim`, `omarchy-settings`, ...), pacman repo names, URLs (`omarchy.org`, `github.com/omacom/...`, `pkgs.omarchy.org`)
- app ids and window classes (`org.omarchy.*`), desktop file names, icon names, D-Bus names
- JSON/i18n KEYS (the left side). Only change VALUES (the right side).
- QML/JS/Lua identifiers, import paths, `.oligarchyrc`, anything under `test/`, `oligarchy-tests/`, `migrations/`, `manual/`, `plans/`, `docs/`.
- non-English files under `default/i18n/<lang>/`. Leave them alone.

Reason: the packages and hooks that Beararchy still receives from upstream look these names up literally. Renaming one breaks updates.

When unsure whether a string is visible: do not change it, add it to `Questions for the maintainer`.

## 4. Tasks

### Task 1: remove web apps, Basecamp, HEY

Edit, in this order:

1. `git rm` these launchers in `applications/`: `Amap Basecamp Bilibili ChatGPT DeepSeek Discord "Google Contacts" "Google Maps" "Google Messages" "Google Photos" HEY Netflix Qwen Spotify Weibo WhatsApp X YouTube Zoom`, each with `.desktop`. Do NOT remove: `Activity Monitor`, `foot`, `Game Vibes`, `Herdr`, `omarchy-agent`, `omarchy-browser`, `omarchy-launch-editor`, `omarchy-terminal`.
2. `git rm` the matching icons in `applications/icons/` that exist: `Amap.png Basecamp.png Bilibili.png ChatGPT.png "Google Contacts.png" "Google Maps.png" "Google Messages.png" "Google Photos.png" HEY.png Netflix.png Weibo.png WhatsApp.png X.png YouTube.png Zoom.png omarchy-discord.png omarchy-spotify.png`. Skip any that do not exist. Keep `omarchy-game-vibes.png`.
3. `git rm bin/omarchy-webapp-handler-hey bin/omarchy-webapp-handler-zoom bin/omarchy-install-cli-basecamp bin/omarchy-install-cli-hey`.
4. `default/regions/global/applications` and `default/regions/cn/applications`: delete every line naming a removed launcher. What remains in global: `Activity Monitor`, `foot`, `Game Vibes`, `Herdr`, `omarchy-agent`, `omarchy-browser`, `omarchy-launch-editor`, `omarchy-terminal`. In cn: same list. Keep the comment lines.
5. `default/hypr/bindings/regions/global.lua`: delete every `o.bind(... webapp = ...)` line and the `Music` (spotify) line. Keep the `Signal` line. `default/hypr/bindings/regions/cn.lua`: delete every `o.bind` line; leave a one-line comment so the file still loads: `-- Beararchy: no region web apps.`
6. `default/applications/mimeapps.list`: delete every line whose value is a removed launcher (`HEY.desktop`, `Zoom.desktop`, and any other removed name). Verify with the grep below.
7. `default/omarchy/omarchy-menu.jsonc`: delete the entries whose key starts with `install.cli.basecamp`, `install.cli.hey`, `remove.cli.basecamp`, `remove.cli.hey`. Keep valid JSON (watch trailing commas: this file allows comments, but check each neighbor line ends with a comma if it is not the last). Also delete any other entry that only references a removed script (find them with the grep below).
8. `config/omarchy/shell.json`: in `dock.pinned`, remove nothing in this task (those pins are handled in task 2).

Verify `[any]`:
```bash
git grep -n -i -E 'basecamp|app\.hey\.com|webapp-handler-(hey|zoom)|install-cli-(basecamp|hey)' -- . ':!manual' ':!default/i18n' ':!migrations' ':!test' ':!docs' ':!plans' ':!agents' ':!bin/omarchy-upgrade-to-quattro'
```
Expected: no output, except lines inside `shell/plugins/notifications/Store.js`, `shell/plugins/dock/DockModel.js`, `bin/omarchy-agent-account-rename`, `bin/omarchy-dev-notification-demo`, and `bin/omarchy-webapp-install`, which are generic comments or app-name tables. Leave those. Anything else printed: fix it.
```bash
for f in default/regions/*/applications; do while read -r n; do [[ -z $n || $n == \#* ]] || [[ -f "applications/$n.desktop" ]] || echo "MISSING: $n in $f"; done <"$f"; done
bash -n bin/omarchy-webapp-install
```
Expected: no `MISSING` lines. Then `jq` cannot parse jsonc comments, so also check braces by eye: run `git diff default/omarchy/omarchy-menu.jsonc` and confirm only whole lines were removed.
`[omarchy]` `./test/cli` and `./test/shell`. Write down which fail. If a test fails because it references a removed thing (a test for `omarchy-install-cli-hey`, say), delete that one test file and say so in the progress file. Any other failure: BLOCKED.

Commit: `beararchy: T1 remove web apps and Basecamp/HEY`.

### Task 2: remove preinstalled apps and Chrome

1. `install/omarchy-base.packages`: delete these lines (exact package names, one per line): `aether cliamp libreoffice-fresh pinta obsidian omacut monologue omacalc omawrite hype signed fantasi flowtunes google-chrome`. Do not remove anything else. Do not remove `omarchy-nvim` here (task 5 does).
2. `default/hypr/bindings/applications.lua`: inside the `if o.preinstalled_bindings_enabled() then` block delete exactly these binds: the two `omacalc` lines, the `cliamp` ("Music TUI") line, the `obsidian` line, the `omawrite` line. Keep every other line (Tmux, Herdr, Docker, Passwords, the region `require_optional`).
3. `config/omarchy/shell.json`: in `dock.pinned` delete `"omacalc"`, `"omawrite"`, `"cliamp"`. Leave `"Game Vibes"` (undecided, section 7). Keep the JSON valid (no trailing comma before `]`).
4. `default/hypr/apps/system.lua`: delete the line `o.window("omacalc", { float = true })`.
5. `default/hypr/windows.lua`: in the `o.transparent_window("(omawrite|1[pP]assword|...)")` regex remove only the `omawrite|` part.
6. `default/applications/mimeapps.list`: delete the two `omawrite.desktop` lines (`text/markdown`, `text/x-markdown`).
7. Leave `bin/omarchy-install-preinstalls` and `bin/omarchy-remove-preinstalls` untouched.

Verify `[any]`:
```bash
git grep -n -E '\b(omacalc|omawrite|omacut|cliamp|flowtunes|fantasi)\b' -- bin default config install shell ':!default/i18n' ':!bin/omarchy-install-preinstalls' ':!bin/omarchy-remove-preinstalls' ':!bin/omarchy-upgrade-to-quattro'
jq . config/omarchy/shell.json >/dev/null && echo shell.json ok
```
Expected: the grep prints nothing except hits in `bin/omarchy-chromium-ytdlp-host`, `bin/omarchy-capture-screenrecording`, `shell/services/AppLibrary.qml` (check each: if it is only a comment or an optional app lookup, leave it). `shell.json ok` is printed.
`[omarchy]` `./test/shell`. Same rule as task 1 for failures.

Commit: `beararchy: T2 remove preinstalled apps and Chrome`.

### Task 3: Herdr Desktop on SUPER+RETURN

Why not change `omarchy-default-terminal`: scripts, TUIs and installers call `xdg-terminal-exec -e <command>`. Herdr Desktop is not verified to accept that, so making it the `xdg-terminal-exec` default could break every TUI and installer. So `foot` stays the scripted terminal and Herdr Desktop becomes the interactive one.

1. Create `bin/omarchy-launch-terminal-herdr-app` (mode 755) with exactly:
```bash
#!/bin/bash

# omarchy:summary=Focus the Herdr desktop app, or launch it

# Matches the window class or title. Verify the real class once with
# `hyprctl clients -j | jq -r '.[].class'` while the app is open.
exec omarchy-launch-or-focus herdr "setsid uwsm-app -- $HOME/.local/bin/herdr-app"
```
2. `default/hypr/bindings/applications.lua`: change the line `o.bind("SUPER + RETURN", "Terminal", o.launch_terminal())` to `o.bind("SUPER + RETURN", "Terminal", { omarchy = "terminal-herdr-app" })`. Check how `{ omarchy = "terminal-herdr" }` is handled in `default/hypr/helpers.lua` and confirm the same form works (it maps to `omarchy-launch-terminal-herdr-app`). If it does not, STOP: BLOCKED.
3. Do NOT change the `SUPER + CTRL + RETURN` Herdr TUI bind.

Verify:
`[any]` `bash -n bin/omarchy-launch-terminal-herdr-app && test -x bin/omarchy-launch-terminal-herdr-app && echo ok`
`[omarchy]` with Herdr Desktop open: `hyprctl clients -j | jq -r '.[].class'`. Write the herdr-app window class in the progress file. If it is not matched by the pattern `herdr`, change the first argument in the script to a word in that class. Then add that class to the terminal-tag regex in `default/hypr/apps/terminals.lua` (add `|<class>` inside the existing group) so clipboard shortcuts treat it as a terminal. If you cannot run this, write `UNVERIFIED (needs omarchy box): herdr-app window class`.

Commit: `beararchy: T3 Herdr Desktop on SUPER+RETURN`.

### Task 4: drop Chrome as the provisioned default browser

1. `bin/omarchy-provision-user` line ~124: change `google-chrome.desktop` to `zen.desktop` in the `xdg-mime default` command. Nothing else in that file.
2. `git rm bin/omarchy-default-browser-offer-chrome bin/omarchy-default-browser-switch-to-chrome`. First `git grep -n -E 'offer-chrome|switch-to-chrome'` outside `manual`, `migrations`, `test`, `i18n`: if anything still calls them, remove that call too; if you cannot tell how, STOP: BLOCKED.

Verify `[any]`: `bash -n bin/omarchy-provision-user`; `git grep -n -E 'offer-chrome|switch-to-chrome' -- . ':!manual' ':!migrations' ':!test' ':!default/i18n'` prints nothing.
Commit: `beararchy: T4 zen default browser, no chrome offers`.

### Task 5: Neovim (replace omarchy-nvim, keep theme sync)

1. `install/omarchy-base.packages`: delete the line `omarchy-nvim`. Keep the `nvim` line.
2. `bin/omarchy-reinstall-configs`: it calls `omarchy-nvim-refresh` / `omarchy-nvim-setup` (lines ~23 to 26). Replace that whole `if ... elif ... fi` block with one call: `omarchy-setup-beararchy-nvim --force`. (That script is created in task 8; `--force` makes it back up the current config and reinstall, which is what "reinstall configs" means.)
3. `bear/nvim/` already contains the maintainer's config plus the three theme-sync files (`lua/plugins/omarchy-theme-hotreload.lua`, `lua/plugins/lualine-transparent.lua`, `plugin/after/transparency.lua`) and `lua/plugins/theme.lua` as a RELATIVE SYMLINK to `../../../../.local/state/omarchy/current/theme/neovim.lua`. Check it is still a symlink: `test -L bear/nvim/lua/plugins/theme.lua && readlink bear/nvim/lua/plugins/theme.lua`. If it is a regular file, replace it: `rm bear/nvim/lua/plugins/theme.lua && ln -s ../../../../.local/state/omarchy/current/theme/neovim.lua bear/nvim/lua/plugins/theme.lua`.
4. Do NOT add any other colorscheme plugin spec to `bear/nvim/lua/plugins/`. A second `colorscheme` setting breaks theme sync. Check: `grep -rn "colorscheme" bear/nvim/lua | grep -v theme-hotreload` should show only `lazy.lua` (install fallback) and no `opts = { colorscheme =` .
5. Do NOT run `omarchy-nvim-setup`; it overwrites the maintainer's config and rewrites xdg-mime defaults to nvim.

Verify `[any]`: the `test -L` command above prints the relative target; `git ls-files -s bear/nvim/lua/plugins/theme.lua` shows mode `120000`.
Commit: `beararchy: T5 neovim config and theme sync`.

### Task 6: branding text (Omarchy to Beararchy, visible strings only)

1. `default/i18n/en/menu.json`, `shell.json`, `keybindings.json`, `cli.json`: change only the VALUES containing the word `Omarchy` to `Beararchy` (examples: `"label": "Omarchy"` becomes `"label": "Beararchy"`; `"bar.pendingUpdates": "Pending Omarchy Updates"` becomes `"Pending Beararchy Updates"`; in `keybindings.json` change `"Omarchy menu": "Omarchy menu"` to `"Omarchy menu": "Beararchy menu"`, key untouched). In `cli.json` change a value only when it is clearly sentence text a person reads; if a value contains a command or path, leave it.
2. `README.md`: replace the first heading `# Omarchy` with `# Beararchy` and the first sentence with `Beararchy is a fork of [Omarchy](https://omarchy.org), a beautiful, fun & agentic Linux distribution by DHH. See AGENTS.md.` Leave the rest.
3. `version`: do not change.
4. Search for other visible strings (do NOT bulk replace; read each hit):
```bash
git grep -n 'Omarchy' -- shell install/login etc config bin default/omarchy ':!default/i18n' ':!bin/omarchy-upgrade-to-quattro'
```
Change a hit only if it is a string shown to a person (QML `text:`, a `gum` or `echo` message, a greeter banner, a notification title, a fastfetch label) and not an identifier from section 3. Each change = one line. Record every file you changed in `BEARARCHY-PROGRESS.md`. Record every hit you were unsure about under `Questions for the maintainer`.

Verify `[any]`: `for f in default/i18n/en/*.json; do jq . "$f" >/dev/null && echo "$f ok"; done` prints ok for all four. `git diff --stat` shows only the files you meant to touch.
`[omarchy]` `./test/cli` and `./test/shell` (the i18n tests compare English to translations; if one fails only because a translation file still says Omarchy, leave it and note it).
Commit: `beararchy: T6 visible branding to Beararchy`.

### Task 7: logo and icon

1. Replace the maze: `cp branding/bear.txt icon.txt`. (`icon.txt` is the About-screen art. `bear.txt` is 10 lines by 27 columns of plain ASCII, which the About animation supports because every character is one column wide.)
2. Wordmark: `logo.txt` is the Omarchy wordmark used by the screensaver, `omarchy-show-logo` and the provisioning screens. On an Omarchy box run `omarchy-ascii Beararchy > /tmp/logo.new` (Delta Corps Priest 1 font, same as upstream). Check it: `wc -L /tmp/logo.new` must be 100 or less, `wc -l` must be 14 or less, and the file must not be empty. Then `cp /tmp/logo.new logo.txt`. If `omarchy-ascii` is unavailable (macOS), do not hand-draw it: leave `logo.txt` alone and write `UNVERIFIED (needs omarchy box): logo.txt wordmark` plus `TODO: run omarchy-ascii Beararchy`.
3. Do not edit `logo.svg`, `icon.png`, the icon font, plymouth or splash files. Those are listed in section 7.

Verify `[any]`: `diff icon.txt branding/bear.txt && echo same`.
Commit: `beararchy: T7 bear icon and wordmark`.

### Task 8: the setup script and the migration

This is the only task that writes code which installs and removes things. Write it, check its syntax, do not run it.

1. Create `bin/omarchy-setup-beararchy-nvim` (mode 755):
```bash
#!/bin/bash

# omarchy:summary=Install the maintainer's Neovim config with Omarchy theme sync
# omarchy:hidden=true

set -euo pipefail

source_dir="$OMARCHY_PATH/bear/nvim"
target="$HOME/.config/nvim"
marker="$target/.beararchy"

[[ -d $source_dir ]] || { echo "Missing $source_dir" >&2; exit 1; }

if [[ -f $marker && ${1:-} != "--force" ]]; then
  exit 0
fi

if [[ -e $target || -L $target ]]; then
  backup="$target.backup.$(date +%Y%m%d-%H%M%S)"
  echo "Backing up $target to $backup"
  mv "$target" "$backup"
fi

mkdir -p "$(dirname "$target")"
cp -a "$source_dir" "$target"
ln -snf ../../../../.local/state/omarchy/current/theme/neovim.lua "$target/lua/plugins/theme.lua"
touch "$marker"
echo "Installed Beararchy Neovim config to $target"
```
2. Create `bin/omarchy-setup-beararchy` (mode 755):
```bash
#!/bin/bash

# omarchy:summary=Apply Beararchy's opinionated setup; safe to run again
# omarchy:hidden=true
# omarchy:requires-sudo=true

set -uo pipefail

failed=()
step() {
  local name=$1
  shift
  echo -e "\n== $name"
  "$@" || failed+=("$name")
}

remove_launchers() {
  local dir="$HOME/.local/share/applications" f
  for f in Amap Basecamp Bilibili ChatGPT DeepSeek Discord "Google Contacts" "Google Maps" "Google Messages" "Google Photos" HEY Netflix Qwen Spotify Weibo WhatsApp X YouTube Zoom; do
    rm -f "$dir/$f.desktop"
  done
  update-desktop-database "$dir" 2>/dev/null || true
}

drop_packages() {
  local pkg
  for pkg in aether cliamp libreoffice-fresh pinta obsidian omacut monologue omacalc omawrite hype signed fantasi flowtunes google-chrome basecamp-cli hey-cli omarchy-nvim; do
    if omarchy-pkg-present "$pkg"; then
      omarchy-pkg-drop "$pkg" || echo "Could not drop $pkg (left installed)"
    fi
  done
}

install_claude() { omarchy-install-ai-cli --check claude || omarchy-install-ai-cli claude; }
install_hermes() { omarchy-install-hermes-cli --check || omarchy-install-hermes-cli --now; }
install_vibe() { omarchy-cmd-present vibe || uv tool install mistral-vibe; }

install_ollama() {
  omarchy-cmd-present ollama && return 0
  local pkg=ollama
  if omarchy-cmd-present nvidia-smi; then pkg=ollama-cuda
  elif omarchy-cmd-present rocminfo; then pkg=ollama-rocm
  fi
  omarchy-pkg-add "$pkg"
}

install_zed() { omarchy-cmd-present zeditor || omarchy-install-editor-zed; }
install_zen() { omarchy-cmd-present zen-browser || omarchy-install-browser zen; }
install_herdr_app() { [[ -x $HOME/.local/bin/herdr-app ]] || omarchy-install-ai-herdr; }

set_branding() {
  mkdir -p "$HOME/.config/omarchy/branding"
  cp "$OMARCHY_PATH/icon.txt" "$HOME/.config/omarchy/branding/about.txt"
  cp "$OMARCHY_PATH/logo.txt" "$HOME/.config/omarchy/branding/screensaver.txt"
}

step "Remove web app launchers" remove_launchers
step "Remove bloat packages" drop_packages
step "Neovim config" omarchy-setup-beararchy-nvim
step "Claude Code CLI" install_claude
step "Hermes (desktop and CLI)" install_hermes
step "Mistral Vibe CLI" install_vibe
step "Ollama" install_ollama
step "Zed" install_zed
step "Zen" install_zen
step "Herdr Desktop" install_herdr_app
step "Default editor: Zed" omarchy-default-editor zed
step "Default browser: Zen" omarchy-default-browser zen
step "Branding" set_branding

if (( ${#failed[@]} > 0 )); then
  echo -e "\nBeararchy setup finished with failed steps: ${failed[*]}" >&2
  echo "Re-run: omarchy-setup-beararchy" >&2
  exit 1
fi

echo -e "\nBeararchy setup complete."
```
Before relying on each helper, confirm it exists and read its `--help`/header: `ls bin/omarchy-pkg-present bin/omarchy-pkg-drop bin/omarchy-pkg-add bin/omarchy-cmd-present bin/omarchy-install-ai-cli bin/omarchy-install-hermes-cli bin/omarchy-install-editor-zed bin/omarchy-install-browser bin/omarchy-install-ai-herdr bin/omarchy-default-editor bin/omarchy-default-browser`. If any is missing: BLOCKED. Check that `omarchy-install-ai-cli --check claude` and `omarchy-install-hermes-cli --check` signal "installed" with exit status 0 (read the script bodies; the header comments say so). If a check form does not exist, drop the `--check` half and rely on the install command being idempotent; write what you did in the progress file.
3. Create the migration: `ts=$(date +%s); printf '%s\n' '' > migrations/$ts.sh` then write exactly:
```bash
echo "Apply Beararchy setup"

omarchy-setup-beararchy || echo "Beararchy setup had failures; run omarchy-setup-beararchy to retry."
```
The timestamp must be larger than the newest existing file in `migrations/` (`ls migrations | sort -n | tail -1`). If it is not, STOP: BLOCKED.
4. `chmod +x` both scripts.

Verify `[any]`: `bash -n bin/omarchy-setup-beararchy bin/omarchy-setup-beararchy-nvim migrations/<ts>.sh && echo syntax ok`; `shellcheck bin/omarchy-setup-beararchy bin/omarchy-setup-beararchy-nvim` if shellcheck exists (warnings about unquoted `$pkg` in loops are not allowed; others are advisory).
`[omarchy]` `./test/cli` (the metadata lint covers the two new scripts) and a dry check of the migration against a scratch home that does NOT run installs: `HOME=$(mktemp -d) OMARCHY_PATH=$PWD bash -n migrations/<ts>.sh`.
Commit: `beararchy: T8 setup script and migration`.

### Task 9: final check and report

1. `git status` must be clean. `git log --oneline origin/main..main` must be empty (everything pushed).
2. Run the full `[omarchy]` suite if you are on an Omarchy box: `./test/all`. Paste the summary lines (not your opinion of them) into `BEARARCHY-PROGRESS.md`.
3. Tick every task in `BEARARCHY-PROGRESS.md` honestly. A task with any `UNVERIFIED` line is "done, with unverified items", not "done".
4. Stop. the maintainer does section 5.

## 5. Installing on a real machine (the maintainer does this, not you)

1. Install stock Omarchy from the official ISO and finish first-run.
2. Make sure `ssh -T git@github.com` works, then: `git clone --filter=blob:none git@github.com:1xxalexx1/beararchy.git ~/omarchy` (the dev channel looks for `~/omarchy`; it would otherwise clone upstream).
3. `omarchy-channel-set dev`, confirm the warning, reboot when asked.
4. `omarchy update`. The Beararchy migration runs setup (removals, installs, defaults). Re-run `omarchy-setup-beararchy` if any step reported a failure.
5. Open Herdr Desktop once and check its window class (task 3), open Zen once so it creates its profile, and pick the Omarchy theme in Herdr's own theme picker if it is not following the system theme.

Known gaps to expect: Omarchy's browser theme sync (`bin/omarchy-theme-set-browser`) covers Chromium-family browsers; Zen is not in it, so Zen will not follow theme changes. Dev channel pulls whatever `main` is; upstream edge packages and this checkout can drift apart.

## 6. Syncing upstream

Done by hand by the maintainer or by an agent the maintainer points at this section. Never automatically.

```bash
git fetch upstream quattro
git log --oneline main..upstream/quattro | head -50   # read what is coming
git merge upstream/quattro                            # on a clean tree only
```
Resolve conflicts like this and nothing else:
- `AGENTS.md`: keep OURS always (upstream's version lives in `agents/UPSTREAM-AGENTS.md`; take their changes into that file).
- Any file this fork deleted (web-app launchers, webapp bindings, preinstalled apps): keep it deleted (`git rm`).
- Package lists: after the merge re-check `install/omarchy-base.packages` for any of the removed names (`git grep -n -E '^(aether|cliamp|libreoffice-fresh|pinta|obsidian|omacut|monologue|omacalc|omawrite|hype|signed|fantasi|flowtunes|google-chrome|omarchy-nvim)$' install/`) and for new web-app launchers in `applications/`. Upstream re-adds things; delete them again.
- Read every new file in `migrations/` before committing. They run on the maintainer's machine.
- Re-run tasks 1, 2 and 6 verification greps.
If a conflict is anywhere else, STOP and ask the maintainer.

## 7. Undecided or deliberately not done (do not touch; ask the maintainer)

- `Game Vibes` launcher, its dock pin, and the `omarchy-games-vibes-*` scripts: Omarchy's AI game maker. Not a web app, not on the preinstall list, not mentioned by the maintainer.
- `omarchy-install-preinstalls` / `omarchy-remove-preinstalls` and their menu entries: left in place; they would restore removed apps if run.
- Unknown first-party apps in `install/omarchy-base.packages` that the maintainer did not rule on: `folio`, `gliff`, `plain`, `omaview`, `omasnap`, `disktree-bin`, `tobi-try`, `localsend`, `gnome-disk-utility`, `mise-bin`, and the Docker/DB/CJK/dictation group he chose to keep.
- Deeper rebrand: boot splash and plymouth (`default/splash/`, `default/plymouth/`), `logo.svg`, `icon.png`, the Omarchy glyph in the icon font (`default/fonts/omarchy/omarchy.ttf`), the pi backdrop mark (`default/agents/pi/extensions/backdrop.ts`), the `omarchy-theme-bg-generate` generated mark, non-English i18n, `manual/`. All need design work or font editing.
- Zen theme sync, and making Herdr Desktop the `xdg-terminal-exec` default.
- Renaming commands, paths, packages or env vars. Not possible while receiving upstream packages.
