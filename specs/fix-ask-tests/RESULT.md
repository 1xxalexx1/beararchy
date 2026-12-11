# RESULT: fix-ask-tests

## Changed
- `test/ask-the-tower/test_ask_the_tower.py` only: setUp now installs a small python wrapper named `bearconfig` in the stub bin instead of a plain symlink. It appends `--backend pacman` to `apply` and `capture` (unless already given) and execs the real `bin/bearconfig`. Tests no longer depend on the host /etc/os-release.
- bearconfig has no env override for the backend (only `--backend`, and only on apply/capture), so the wrapper was the way to force it.

## Production path
`bin/omarchy-ask-the-tower` and `default/ask-the-tower/ask_the_tower.py` never pass `--backend` or mention pacman; bearconfig picks the backend from /etc/os-release. No change needed.

## Commands
- `python3 -m unittest discover test/ask-the-tower` before: 4 failures, 2 errors. After: `Ran 16 tests ... OK`.
- `python3 -m unittest discover test/bearconfig`: `Ran 189 tests ... OK`.
- Shell tests: unchanged, not run (not touched).

## Unverified
Run only on this Debian host; not run on an Arch host.
