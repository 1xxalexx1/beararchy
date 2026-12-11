# Test debt — result

Worked on branch `vibe-test-debt` only (worktree `beararchy-b15a5651676c/vibe-test-debt`). Nothing pushed, nothing merged, no other branch or repo touched. Commits: `277e17dd0` (runner), `db637cbfe` (host-dependent skips), `e38dc68d7` (PATH fixes), plus this file.

The host is the tower: Debian 13, 8 cores, not an Omarchy box. It has mawk but no gawk, no lua, socat, gum, bsdtar or pacman-conf, `python3` but no `python`, bash 5.2.37, the `omarchy` font only user-local (`~/.local/share/fonts`), no Wayland compositor, `/dev/ttyN` not readable, zoneinfo present, and `sudo` behind a password. A resident QEMU VM and, at times, a sibling worktree's own suite run added load.

## The three named tests

### 1. `provision-owner-keyboard-test.sh` — fails

Root cause: `brand_logo()` in `bin/omarchy-provision-owner` measures a logo's width with `awk length`, which counts characters only under gawk in a UTF-8 locale. This host's awk is mawk, which always counts bytes, so the six-dot braille OEM logo measures 19 columns instead of 7:

```
$ bash test/shell.d/provision-owner-keyboard-test.sh
...
ok - a declined agreement comes back until it is accepted or the machine is shut down, and acceptance is recorded
not ok - a console given the dots draws the OEM's logo
exit=1 (3.5s alone)
```

The production code is right where it runs — Omarchy ships gawk, and the same width is what draws the console centered. The test is right about the intent. The host's awk is the wrong tool for the assertion, so the test now probes `awk 'BEGIN { print length("⣿") }'` and skips that one block with a clear message when awk counts bytes. The block is skipped whole or run whole; no assertion was weakened. With the guard the whole file passes here for the first time — including every section after the block, which had never been reached on this host: 42 `ok`, 3 skips (gum, the new gawk skip, and the pre-existing no-readable-VT skip).

### 2. The suite hang — "hangs the runner when run in the suite although it finishes alone"

Root cause, found live in a frozen suite run: `test/shell.d/dev-env-path-test.sh` runs `bash --norc -ic ...` because it tests interactive-shell behavior. `test/shell` ran every file in the runner's own process group, inheriting the session's controlling terminal whenever the suite is started by an agent or harness rather than a foreground terminal. The interactive bash's job-control setup then calls tcsetpgrp from a background process group, and the kernel stops the entire group. Verified on the first suite run: the runner, xargs and every parallel test file frozen in state `T`, and the interactive bash holding `fd 255 -> /dev/tty`:

```
$ ps -eo pid,ppid,pgid,tty,stat,args | awk '$4 == "T"'
2284234 ... pts/5 T /bin/bash ./test/shell
2284944 ... pts/5 T xargs -0 -P 8 -n 1 bash -c run_one "$1" 0 _
2397927 ... pts/5 T bash -c run_one ... factory-reset-dispatch-test.sh
2384743 ... pts/5 T bash -c run_one ... update-stay-awake-security-test.sh
...
$ ls -l /proc/2398626/fd/255
lr-x------ ... 255 -> /dev/tty    # bash --norc -ic ... (dev-env-path-test.sh)
```

That is why it "finishes alone" (an interactive or terminal-free run is in the foreground group or has no terminal) but hangs the suite. Everyone mid-pool — including the two tests below — froze as collateral, which is how they earned their place on the list.

Fix (`test/shell`, `run_one`): each file now runs under
`setsid -w timeout --kill-after=15s "${OMARCHY_TEST_FILE_TIMEOUT:-900}"`. In its own session there is no controlling terminal, so an interactive bash reports "no job control" — the exact mode dev-env-path already redirects to `/dev/null` and is written for — and a hung file fails as a timeout instead of holding the pool open. Verified with a synthetic hung file:

```
$ OMARCHY_TEST_FILE_TIMEOUT=5 bash test/shell   # with hang-test.sh: `sleep 97`
runner-exit=1 elapsed=5s
[test/shell] hang-test.sh hit the 5s per-file timeout and was killed
1 of 2 test files failed:
  test/shell.d/hang-test.sh
```

The note is appended only when a file actually spent its whole budget, because a test can exit 124 from a `timeout` of its own (restart-shell-test does: its own inner 5s). `test-runner-test.sh`, which drives the real runner, passes (twice).

### 3. `factory-reset-dispatch` and the two-UID probe in `update-stay-awake-security`

Neither is broken on this host; both were collateral of the group stop above.

- `factory-reset-dispatch-test.sh` passes alone — `exit=0`, 15 `ok`, 2.6s — and passed in the suite once the runner was fixed. No test or code change; the "hang" was the freeze.
- `update-stay-awake-security-test.sh` passes alone — `exit=0`, 15 `ok`, 1 skip. The two-UID probe skips with its existing clear message because the two-range uid map needs newuidmap, which this host lacks:

```
$ unshare --user --mount --fork --map-users=0:1000:1 --map-users=1000:100000:2 ... --setuid=0 --setgid=0 /usr/bin/bash -c '...'
unshare: failed to execute newuidmap: No such file or directory   (exit 127)
```

That skip (`ok - cross-UID fallback probe: two-UID mount namespace unavailable # SKIP`) is honest and pre-existing; nothing needed changing. One note: the helper prints "The update sleep inhibitor did not become ready." during the failed-inhibitor-launch check — that is expected output of a deliberately failing start, not a flake.

## Tests failing on a clean main only because of this host

Found by running the whole suite once on clean main under a throwaway copy of the runner that only added the same setsid+timeout wrapper (untracked, deleted afterwards). Each of these now skips the part that needs the missing dependency, with a message naming it:

| Test | Missing here | Why it failed |
|---|---|---|
| provision-owner-keyboard-test.sh | gawk in a UTF-8 locale | `brand_logo` width counts bytes under mawk (above) |
| bar-test.sh | gawk (with magick) | `omarchy-bar-text-color`'s analysis awk uses gawk-only `strtonum`/`asort`; empty result falls back to the theme color, e.g. expected `#101315`, got `#cacccc` |
| theme-templates-test.sh | gawk | the renderer keeps each line's terminator in gawk's `RT`, which mawk never sets: the whole rendered file came out as one line |
| theme-set-budget-test.sh | gawk | the switch renders templates through gawk; its tool list already required it |
| theme-staging-test.sh | the omarchy font, system-wide | `magick: unable to read font 'omarchy'` under the scratch HOME — a user-local `~/.local/share/fonts/omarchy.ttf` is invisible to the theme staging, and its warning broke the "reports nothing ignored" assertion |
| dev-env-path-test.sh | bash 5.3 | the PS0 title uses `${| ... }`, which bash 5.2 prints literally: `${| _omarchy_set_title; }` |
| factory-reset-accounts-test.sh | userdel/usermod on PATH | the reset drives the real account tools; on Debian they sit in /usr/sbin, which this session's PATH lacks — `userdel: command not found` in the fixture's reset.log |

No tzdata-class failures: `/usr/share/zoneinfo` is present here, and the tests that read timezone data pass.

Two baseline failures were not host gaps but real test bugs, and are fixed properly instead of skipped:

- `menu-plugin-test.sh` ran `bin/omarchy-menu-plugin` without the checkout's bin on PATH, so the `omarchy-i18n` it calls was never found: exit 127, zero output. Now `PATH="$STUB_DIR:$ROOT/bin:$PATH"`.
- `battery-status-test.sh` had the same hole across 25+ invocations; one `export PATH="$ROOT/bin:$PATH"` after base-test.sh fixes them all.

Also recorded, left as-is: the runner's own compositor-group scan uses gawk-only awk (3-arg `match`), so on this host every test lands in the noncomp pool. Benign without a compositor — compositor tests skip themselves — but worth knowing; `./test/shell` prints `awk: line 10: syntax error` at startup here.

## Counts — whole `test/shell.d` suite, outer hard timeout 1500s

| Run | Files | Failed | Files with skipped checks | Result |
|---|---|---|---|---|
| Clean main, untouched runner | froze after ~36 | — | — | whole process group stopped; killed, exit 137 |
| Clean main, throwaway setsid+timeout runner | 317 | 61 | 47 | exit 1, ~9 min |
| This branch, fixed runner (final code) | 317 | 51 | 53 | exit 1, ~8 min |

Fixed between the last two: bar-test, battery-status, dev-env-path, factory-reset-accounts, menu-plugin, provision-owner-keyboard, theme-set-budget, theme-staging, theme-templates (9 by the changes above), plus default-agent-test, whose baseline failure ("the show names the model...") did not reproduce in either post-fix run — a load-sensitive terminal-show check I did not touch. No file hit the runner's per-file timeout in the final run, and no previously passing test regressed (checked file by file).

Left failing on this host, on purpose: 17 lua tests, browser-handoff and shell-ipc (socat), chromium-extensions (bsdtar), pacman-templates (pacman-conf), input-indicator and input-method (no `python` name), update-hangup (gum), menu-test (node 20.19 crashes in `MenuModel.js` searchScore), and the pacman/systemd/sudo-flavored family that presumes an installed Omarchy (update-*, provision-user, nopasswd-sudo-expiry, sleep-lock, snapshot-create, system-power, idle, lid-inhibit, keyboard-layout, desktop-entries, dictation, monitor-modeless, omarchy-kernel, powerprofiles-set, restart-shell (its own 5s inner timeout under load), channel-switch, pi-web-search, passwordless-grant-lifecycle, region-pacman, xbox-controllers-install, hyprland-window-close-all, dev-link). These are either missing commands the framework deliberately fails on (`require_command`), Arch-vs-Debian differences, or possible real bugs worth a look on an Omarchy box (menu-test's node crash first among them); skipping them wholesale would hide more than it says.

## Commands run, with real results

- `bash test/shell.d/provision-owner-keyboard-test.sh` — before: `exit=1`, `not ok - a console given the dots draws the OEM's logo`; after: `exit=0`, 42 `ok`, 3 skips.
- `bash test/shell.d/factory-reset-dispatch-test.sh` — `exit=0`, 15 `ok` (before and after; unchanged).
- `bash test/shell.d/update-stay-awake-security-test.sh` — `exit=0`, 15 `ok`, 1 skip (before and after; unchanged).
- The other touched tests, each alone after the change: factory-reset-accounts 1 ok/1 skip, bar 243 ok/2 skips, theme-set-budget 1 ok/1 skip, theme-templates 1 ok/1 skip, theme-staging 10 ok/1 skip, menu-plugin 9 ok, battery-status 12 ok, dev-env-path 22 ok/1 skip — all `exit=0`, zero `not ok`.
- `bash -n` on all ten changed files: all OK. shellcheck is not installed here.
- `bash test/shell.d/test-runner-test.sh` — `exit=0`, 0 `not ok` (twice, before and after the timeout-note fix).
- Synthetic hang through the fixed runner — killed at the per-file timeout, other file still ran, suite finished (output above).
- Full suite three times (numbers above); the frozen run inspected live with `ps`/`/proc/*/fd` while stopped.

## Unverified

- The two-UID probe's in-namespace assertions: they cannot run here (no newuidmap, and sudo needs a password, so the probe could not be exercised as root either). Only its clean skip is verified.
- Compositor and headless paths: no Wayland/Hyprland on this host; those tests skip. The `setsid` change is untested against a real headless Hyprland run.
- On an Omarchy box every guard added here should simply pass and change nothing (gawk, bash 5.3, system font, /usr/bin account tools are all present); that was not run, since this host is not one.

## Open questions

- menu-test's node crash (`MenuModel.js` searchScore under node 20.19.2) — real bug or node-version gap? Worth a look where a newer node runs.
- default-agent-test's terminal-show check is load-sensitive; it failed once in a heavily loaded pool and passed twice since. Its inner timings might deserve the same treatment the stay-awake tests got, but nothing was changed without a reproducing failure.
- Installing gawk, lua, socat, bsdtar and the `python` name on this tower (or adding them to the overnight-run PATH) would turn most remaining failures into passes or real signals; that is a host decision, not made here.
