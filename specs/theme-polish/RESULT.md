# Beararchy theme polish — result

Branch: `vibe-theme-polish` (worktree `~/.vibe/worktrees/beararchy-b15a5651676c/vibe-theme-polish`). Nothing pushed, nothing merged.

## What changed

New files under `themes/beararchy/`, nothing else in the repo touched:

- `themes/beararchy/backgrounds/bear.png` — 3840x2160, 8-bit PNG, 31 932 bytes. The hero: the bear mark (`branding/bear.txt`, the repo's own ASCII art) in the accent `#7fcf8e` on the flat background `#121b14`, centered — same recipe as `bin/omarchy-theme-bg-generate` uses for the maze glyph, at the same 3840x2160. It sorts first, so a first switch to the theme picks it.
- `themes/beararchy/backgrounds/calm-bear.jpg` — 3840x2160, JPEG q92 4:4:4, 186 053 bytes. Calm variant: a large bear in the palette's dim field ramp `#2b4a32` on a radial glow from `#1c2b20` (center) to `#0b110d` (edges).
- `themes/beararchy/backgrounds/calm-field.jpg` — 3840x2160, JPEG q92 4:4:4, 128 527 bytes. Calm variant: a plain vertical gradient `#0e1610` → `#2b4a32`, no mark.
- `themes/beararchy/preview.png` — regenerated, 2560x1440, 8-bit PNG, 48 087 bytes (the old one was a 1280x720 16-bit render). Shows the theme: the sage field, the bear in the accent, the Beararchy wordmark (`logo.txt` block art) in `bright_foreground` `#e3eee1`, and an 8-swatch palette strip from `colors.toml` (`#2b4a32 #4f6b55 #7fcf8e #aee3b8 #eef0c8 #d9a56f #86b4d0 #d98a85`).

All art was generated locally with ImageMagick 7.1.1-43 from `themes/beararchy/colors.toml` plus the repo's own `branding/bear.txt` and `logo.txt`. No network art, no copyrighted art. JPEG for the two gradients (a 16-bit PNG of the radial variant was 4.5 MB; JPEG has no banding at these ramps), PNG for the flat hero and the preview.

Generation commands (run from the repo root, with `sed 's/\\/\\\\/g'` because IM7's `-annotate` otherwise eats a backslash before a newline and corrupts the multiline bear):

```bash
sed 's/\\/\\\\/g' branding/bear.txt > /tmp/bear-esc.txt
magick -size 3840x2160 xc:'#121b14' -font DejaVu-Sans-Mono -pointsize 110 \
  -fill '#7fcf8e' -gravity center -annotate +0+0 "$(cat /tmp/bear-esc.txt)" themes/beararchy/backgrounds/bear.png
magick -size 3840x2160 radial-gradient:'#1c2b20'-'#0b110d' -font DejaVu-Sans-Mono -pointsize 150 \
  -fill '#2b4a32' -gravity center -annotate +0+0 "$(cat /tmp/bear-esc.txt)" \
  -quality 92 -sampling-factor 4:4:4 themes/beararchy/backgrounds/calm-bear.jpg
magick -size 3840x2160 gradient:'#0e1610'-'#2b4a32' -quality 92 -sampling-factor 4:4:4 \
  themes/beararchy/backgrounds/calm-field.jpg
magick -size 2560x1440 xc:'#121b14' \
  -font DejaVu-Sans-Mono -pointsize 72 -fill '#7fcf8e' -gravity center -annotate +0-240 "$(cat /tmp/bear-esc.txt)" \
  -font DejaVu-Sans-Mono -pointsize 15 -fill '#e3eee1' -gravity center -annotate +0+430 "$(sed 's/\\/\\\\/g' logo.txt)" \
  -draw "fill '#2b4a32' rectangle 476,1270 656,1334" \
  -draw "fill '#4f6b55' rectangle 700,1270 880,1334" \
  -draw "fill '#7fcf8e' rectangle 924,1270 1104,1334" \
  -draw "fill '#aee3b8' rectangle 1148,1270 1328,1334" \
  -draw "fill '#eef0c8' rectangle 1372,1270 1552,1334" \
  -draw "fill '#d9a56f' rectangle 1596,1270 1776,1334" \
  -draw "fill '#86b4d0' rectangle 1820,1270 2000,1334" \
  -draw "fill '#d98a85' rectangle 2044,1270 2224,1334" \
  -depth 8 themes/beararchy/preview.png
```

## Per-app files: what the comparison showed, and why nothing else was added

Compared against the shipped themes: `themes/everforest` and the other real upstream themes ship `neovim.lua` + `vscode.json` (and some ship `chromium.theme`, `btop.theme`, `hyprland.lua`, `keyboard.rgb`, `shell.lock.toml`, `hardware`) to point apps at that theme's real upstream editor/extension or to pin specific behavior. `themes/jade-horse` ships only `colors.toml` + `preview.png` and relies entirely on the rendered templates. Beararchy is a house palette with no upstream editor theme to point at, so jade-horse's shape is the correct one: the existing `default/themed/*.tpl` templates generate every app config from `colors.toml`. `omarchy-theme-set-templates` never overwrites a file the theme ships, so adding static copies would only fork the palette into a second place to maintain. Verified below that every app the spec names picks the theme up through the templates.

Icons choice: left to the existing derivation. `bin/omarchy-theme-icon-palette` on beararchy's colors derives `icon_main #7fcf8e` (the accent) and `icon_mark #d9a56f` (the palette's own orange — same mechanism that made catppuccin pin `icon_mark` explicitly, but here the derived value is already a palette color). Forcing the mark to sage would put sage dots on sage gradient bodies; the amber mark is the visible, correct choice. The headless run drew 181 icons with these colors.

## Acceptance checks (real commands, real output)

### 1. Headless theme set in a scratch HOME

```bash
S=$(mktemp -d)
HOME=$S OMARCHY_PATH=$PWD OMARCHY_THEME_HEADLESS=1 \
  PATH="$PWD/bin:/tmp/gawk-prefix/bin:$PATH" \
  bin/omarchy-theme-set Beararchy
```
Output: none. Exit: 0. `cat $S/.local/state/omarchy/current/theme.name` → `beararchy`. Background link → `$S/.local/state/omarchy/current/theme/backgrounds/bear.png`.

Generated files staged into the scratch theme (`ls $S/.local/state/omarchy/current/theme`):

```
alacritty.toml    btop.theme      chromium.theme   claude.json   colors.toml
fcitx5-theme.conf foot.ini       ghostty.conf     gum_env.lua   helix.toml
herdr-app.json   hermes.yaml     hyprland.lua     hyprland-preview-share-picker.css
keyboard.rgb      kitty.conf      neovim.lua       obsidian.css  pi.json
preview.png       qtengine.colors shell.toml       t3code.css    t3code.json
vscode-theme.json zen.css         backgrounds/ (bear.png, calm-bear.jpg, calm-field.jpg)
```

The background cycle for the same theme re-run picks the next file in sorted order (bear.png → calm-bear.jpg → calm-field.jpg), per `choose_theme_background`.

Palette pickup per app, `grep -ci '7fcf8e'` per staged file:

```
herdr-app.json 3   zen.css 2   chromium.theme 0 (by design: it holds background_rgb "18,27,20" = #121b14)
btop.theme 7       hyprland.lua 1 (active border #7fcf8e)   shell.toml 7
neovim.lua 2       kitty.conf 3   alacritty.toml 1   foot.ini 1   ghostty.conf 1
```

`neovim.lua` is the full aether.nvim colorscheme with the beararchy palette (bg `#121b14`, fg `#cfe0cd`, accent `#7fcf8e`, ...), which is what `~/.config/nvim/lua/plugins/theme.lua` symlinks to and the hotreload plugin watches. `herdr-app.json` carries background/foreground/selection/cursor/ansi16 in the palette. 181 app icons were drawn into the scratch run's `current/icons` with fills `#0b110d #121b14 #e3eee1 #d9a56f #7fcf8e #7e977f`.

### 2. Theme tests before and after

Run as `bash test/shell.d/<file>` per file. Before any change, and again after, identical results:

```
PASS theme-background-memory-test.sh    PASS theme-set-retint-order-test.sh
PASS theme-install-guards-test.sh       PASS theme-set-retroarch-test.sh
PASS theme-intro-switch-test.sh         PASS theme-set-splash-test.sh
PASS theme-set-browser-test.sh          PASS theme-set-tmux-test.sh
PASS theme-set-budget-test.sh           PASS theme-staging-test.sh
PASS theme-templates-test.sh
```

Also `PASS vscode-theme-test.sh` (beararchy ships no `vscode.json`, and `omarchy-theme-set-vscode` falls back to the generated `vscode-theme.json` as the `local.omarchy-theme` extension — verified in the script and covered by that test).

As a broader check, `./test/cli` exits 0 (last lines: `ok - command listings omit installed runtime copies`).

### Test environment on this box (Debian 13, not an Omarchy box)

The first baseline run failed three tests for environment reasons, all fixed by shims that make this box behave like an Omarchy box for the tests only; no repo or system files were changed:

- `awk` here is mawk, which lacks `RT`, so `omarchy-theme-set-templates`' renderer dropped every newline (`theme-templates-test.sh`) and the staged `keyboard.rgb` never existed for the keyboard retint (`theme-set-budget-test.sh` "qmk_hid via"). Fixed by extracting Debian's `gawk` 5.2.1 (plus `libsigsegv2`, rpath-patched) into `/tmp/gawk-prefix` and putting `awk -> gawk` first in PATH for the runs. Omarchy (Arch) has gawk as awk.
- `theme-staging-test.sh` needs the `omarchy` icon font for `magick -font omarchy` inside a scratch HOME. Exposed via `FONTCONFIG_FILE=/tmp/fontconfig-omarchy.conf` pointing at a copy of `default/fonts/omarchy/omarchy.ttf`; on an Omarchy box the font is installed system-wide. (A copy I briefly put in `~/.local/share/fonts` for testing was removed again.)
- `./test/cli` calls `python`; shimmed `python -> python3`.

With those in place the full baseline (before my change) and the after-run both pass 11/11 theme tests, so the "passed before still pass" acceptance holds with margin.

## Unverified

- No compositor here (Debian, no Hyprland/Quickshell): the non-headless switch — live retint hooks, background transition/intro, shell picking up `shell.toml`, Herdr and Zen on screen — did not run. Only the headless path and the stubbed-budget harness did.
- The look was checked via pixel sampling and low-res dumps, not on a real display.
- `./test/shell` in full (compositor shards) and `./test/all` were not run.

## Open questions

- None blocking. Two judgment calls to flag: JPEG (not PNG) for the two gradient wallpapers; and `calm-bear.jpg`'s ghost bear is deliberately subtle (`#2b4a32` on `#1c2b20`→`#0b110d`) — say the word and it gets bumped toward `#4c8a58`.
