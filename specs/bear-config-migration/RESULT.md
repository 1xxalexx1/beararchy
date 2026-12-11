# RESULT: ~/.config/bear -> ~/.config/bearcub migration

## What changed

- `bin/omarchy-migrate-bear-config` (new, 755, `# omarchy:summary=`, `# omarchy:hidden=true`): the move logic as a bin command. It resolves the config base the way bearcub does (`$XDG_CONFIG_HOME` when absolute, else `$HOME/.config`, verified against `~/coding/bearcub/internal/canon/store.go` and `internal/workspace/workspace.go`), then:
  - neither dir exists: no-op, silent, exit 0;
  - old only: `mv bear bearcub`, prints a note;
  - both exist: the live bearcub config is untouched and the old dir is kept as a dated backup (`$base/bear.backup.<YYYYmmdd-HHMMSS>`, uniquified on collision), with a note saying where it went and that nothing was merged or overwritten.
  - Idempotent by construction: after any run the old path is gone, so later runs are silent no-ops. Per `agents/skills/migrations.md` ("If a migration needs logic worth testing, put that logic in a `bin/` command the migration calls and test the command") the test targets this command, not the migration file.
- `migrations/1797006706.sh` (new, 0644, no shebang, starts with an echo; timestamp newer than the previous latest `1796763218.sh`): calls `omarchy-migrate-bear-config`. A real failure (e.g. `mv` cannot rename) exits non-zero and stays pending; no `|| true`.
- `test/shell.d/bear-config-migration-test.sh` (new): the four acceptance scenarios plus one for `XDG_CONFIG_HOME`, all against scratch homes.

## Reference updates

The spec asked to update any reference to the new path in `bin/`, `default/`, docs, and bearconfig sections. None existed — the repo already uses `~/.config/bearcub` everywhere it names the conductor's config (specs/ask-the-tower, TODO.md's own entry) and the conductor itself lives in the separate `~/coding/bearcub` repo (already renamed there in commit `e85c35a`). Sweep output:

```
$ grep -rn "config/bear" bin/ default/ docs/ config/ shell/ profiles/ bear/ install/ applications/
 | grep -v "bearcub|bearconfig|beararchy" | wc -l
0
```

False-friend-only hits elsewhere ("bearer" tokens, German "bearbeiten", beard shaders in `default/games/`) were left alone.

## Commands run, with real results

New test, direct run:

```
$ bash test/shell.d/bear-config-migration-test.sh
ok - old only: moved to bearcub with a note
ok - both present: nothing destroyed, note printed
ok - neither present: no-op
ok - run twice: second run is a no-op
ok - XDG_CONFIG_HOME: the move follows the base dir
exit=0
```

Migration file against a scratch home (the `agents/skills/migrations.md` recipe), twice:

```
$ scratch=$(mktemp -d); mkdir -p "$scratch/.config/bear"; echo data >"$scratch/.config/bear/x.toml"
$ HOME="$scratch" PATH="$PWD/bin:$PATH" bash -euo pipefail migrations/1797006706.sh
Move ~/.config/bear to ~/.config/bearcub
Moved /tmp/tmp.7uCbXaB8aW/.config/bear to /tmp/tmp.7uCbXaB8aW/.config/bearcub (the bear conductor was renamed bearcub).
$ HOME="$scratch" PATH="$PWD/bin:$PATH" bash -euo pipefail migrations/1797006706.sh
Move ~/.config/bear to ~/.config/bearcub
(silent, exit 0)
```

Neighbouring migration tests:

```
$ bash test/shell.d/migrate-scope-test.sh
ok - migration runner detects pending migrations
ok - migration runner runs all migrations
ok - migration runner clears completed migration notifications
ok - migration runner skips completed migrations
ok - migration runner detects no pending migrations
ok - migration runner does not mark failed migrations complete
ok - migration runner defers a migration that exits 75
ok - migration queue uses a private file descriptor instead of migration stdin
exit=0
$ bash test/shell.d/migrate-notify-test.sh
ok - migration notifier ignores users with no pending migrations
ok - migration notifier reports pending migrations
ok - migration notifier sends a notification for pending migrations
ok - migration notifier stays quiet while omarchy update holds its lock
ok - migration notifier resumes notifying after the update releases the lock
ok - migration notifier re-checks for an update after waiting for the notification server
ok - migration notifier ignores a held update lock in shared /tmp
ok - migration notifier lets the shell own the click instead of waiting for it
exit=0
$ bash test/shell.d/tailscale-prompt-test.sh
ok - skip is remembered and installs nothing
ok - an answered question is not asked again
ok - accepting runs the installer and is remembered
ok - a failed setup stays open
ok - Ctrl+C or no terminal leaves the question open
exit=0
```

`privileged-heredoc-test.sh` (scans every shell source under `bin/`, `install/`, `migrations/`, `default/`, so the two new files are in scope):

```
ok - the scan reaches the privileged-write scripts (292 files)
ok - no privileged write embeds an install-time expansion through an unquoted heredoc
... 30 more ok lines ...
exit=0
```

The `test/cli` metadata lint never reached its bin-metadata block because the suite aborts earlier (see Unverified), so its exact Python was run standalone over all executable `bin/omarchy-*` files:

```
ok - all executable bins have slim self-documenting metadata
```

Syntax and whitespace:

```
$ bash -n bin/omarchy-migrate-bear-config && bash -n migrations/1797006706.sh && echo "syntax ok"
syntax ok
$ git diff --check && echo "diff-check ok"
diff-check ok
```

## Unverified

- `./test/cli` as a whole does not pass on this machine, before and after this change (verified with `git stash -u` on a clean tree: identical failure). This box has `mawk 1.3.4`; `test/cli` uses gawk's three-argument `match()`, so it dies with `awk: line 77: syntax error at or near ,` and `not ok - commands lists documented commands`. Environmental, not caused by these files. `gawk` is not installed here and installing it is out of scope for this task.
- `shellcheck` is not installed on this box, so the new shell files were not shellchecked; only `bash -n` and the suite's own scanners ran.
- The full `./test/shell` suite (500+ files) was not run; the spec asked for the new test plus neighbouring migration tests, which were run and pass. The new test lands in the parallel `noncomp` group (no `require_compositor`/`require_quickshell`).
- The migration was never run against the real `$HOME`, only against `mktemp -d` scratch homes. It ships to the real machine the next `omarchy update`.

## Open questions

- The spec's "leave a note, keep a backup copy if both exist" was read as: keep the new config live, move the old dir aside to a dated `bear.backup.<timestamp>` sibling (nothing destroyed, note printed). If the maintainer would rather the old dir simply stay put untouched in the both-exist case, that is a two-line change in `bin/omarchy-migrate-bear-config` and the test's both-present case.
- TODO.md's line about this work ("Migrate `~/.config/bear` to `~/.config/bearcub`; README pass for the rename; dismiss the secret-scanning alert on bearcub") was left as-is: the migration is only half of that line, and it only lands when it ships, not from this branch.
