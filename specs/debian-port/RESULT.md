# Result: bearconfig on Debian (`apt` backend)

Branch: `agy-debian-port` (unpushed, unmerged).

## What changed

- `bin/bearconfig`:
  - Added a package-backend abstraction (`PacmanBackend`, `AptBackend`, `PACKAGE_BACKENDS`, `get_package_backend`) behind `plan_packages` and `capture_packages`. `PacmanBackend` preserves existing Arch/Omarchy behaviour byte-for-byte.
  - Added `/etc/os-release` (`ID` / `ID_LIKE`) auto-detection (`parse_os_release`, `detect_backend_from_os_release`) selecting `pacman` for Arch/Arch-like and `apt` for Debian/Ubuntu/Debian-like distros, plus `--backend {pacman,apt}` CLI override on top-level, `apply`, and `capture`. Unknown/missing `/etc/os-release` reports `unsupported here` with a hint to pass `--backend`.
  - Implemented `AptBackend`:
    - Installed state via `dpkg-query -W -f='${Status}\n' <pkg>` (requires exact `install ok installed` status, avoiding false positives on `deinstall ok config-files`).
    - Apply via `apt-get install -y --no-install-recommends <pkg>` (and `apt-get remove -y <pkg>` for explicit `[packages].remove` entries) with `DEBIAN_FRONTEND=noninteractive`. Uses `sudo` for non-root users and runs directly when running as root (`uid 0`, where `State.sudo_usable()` also returns `True`).
    - Package-name mapping via `profiles/package-map.toml` (`load_package_map`, `parse_package_map`). Mapped strings install/remove under the apt name; `{ skip = "<reason>" }` entries emit a `skipped on apt:` note with the reason; unmapped names emit an `unsupported here:` note rather than guessing. `[packages].aur` entries are never installed on `apt` (skipped with their map reason, or reported unsupported).
    - `capture` on `apt` reads `apt-mark showmanual` and reverse-maps known apt names back to canonical Arch names.
  - Excluded `package-map.toml` (`NON_PROFILE_FILES`) from `profile_entries()` and `resolve_profile()` so it is not listed or loadable as a machine profile.
  - Left `services` (`systemctl`), `defaults.shell`, desktop (`theme` / `defaults`), `git`, `dotfiles`, and `hooks` unchanged. No `omarchy-*` scripts or ISO repo files were touched.
- `profiles/package-map.toml`:
  - Shipped `[apt]` mapping table covering every package name across all shipped profiles (`base`, `dev`, `example`, `local-ai`, `minimal`, `server`), verified against Debian 13 (`trixie`) apt repositories (`fd -> fd-find`, `openssh -> openssh-server`, `docker -> docker.io`, `nvim -> neovim`, and explicit skips with reasons for `mise-bin`, `uv`, and `zen-browser-bin`).
- `test/bearconfig/test_backends.py`:
  - Added 23 unit tests covering `/etc/os-release` backend detection and `--backend` CLI overrides, shipped `profiles/package-map.toml` completeness (every package in every shipped profile mapped or explicitly skipped) and schema validation, side-by-side plan output for both `pacman` and `apt` backends from fixtures (including root vs non-root, skipped, unmapped, AUR, missing helpers/map), `dpkg-query` status handling, `apt` apply/failure/env behavior, `apt` capture reverse-mapping, and `profile:server` planning on a Debian 13 fixture.
- `test/bearconfig/test_plan.py`, `test/bearconfig/test_apply.py`, `test/bearconfig/test_capture.py`, `test/bearconfig/test_profiles.py`:
  - Made existing Arch-oriented fake states pin `backend="pacman"` so the suite is hermetic regardless of whether it runs on Arch or Debian; added `dpkg-query` to `DryRunTest.READ_ONLY`; filtered `NON_PROFILE_FILES` out of `ShippedProfilesTest.shipped()`.
- `docs/bearconfig.md`:
  - Replaced `### Debian port (not implemented)` with `### Debian / Ubuntu (apt backend)` and updated the `[packages]` row in the Fields table.

## Commands run and real output

### 1. Unit tests and syntax/diff checks

```
$ python3 -m unittest discover test/bearconfig && git diff --check && python3 -m py_compile bin/bearconfig
...................................................................................................................................................................................
----------------------------------------------------------------------
Ran 179 tests in 0.514s

OK
```

### 2. Debian 13 (`debian:13`) Docker proof (`check`, `--dry-run`, real apply in throwaway container, idempotency re-check)

```
$ docker run --rm -v "$PWD:/repo:ro" -e OMARCHY_PATH=/repo debian:13 bash -euo pipefail -c '
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq >/dev/null
apt-get install -y --no-install-recommends -qq python3 >/dev/null

echo "=== OS ==="
grep -E "^(PRETTY_NAME|ID|VERSION_ID)=" /etc/os-release
python3 --version

echo "=== 1. bearconfig check profile:server ==="
/repo/bin/bearconfig check profile:server

echo "=== 2. bearconfig apply profile:server --dry-run ==="
/repo/bin/bearconfig apply profile:server --dry-run

echo "=== 3. bearconfig apply profile:server --yes (real apply in throwaway container) ==="
/repo/bin/bearconfig apply profile:server --yes

echo "=== 4. bearconfig apply profile:server --only packages --dry-run (idempotency re-check) ==="
/repo/bin/bearconfig apply profile:server --only packages --dry-run

echo "=== 5. dpkg-query verification ==="
dpkg-query -W -f="\${Package}\t\${Status}\n" bat btop eza fd-find fzf git ripgrep zoxide fail2ban htop openssh-server rsync tmux ufw
'
```

Output (exit code `0`):

```
=== OS ===
PRETTY_NAME="Debian GNU/Linux 13 (trixie)"
VERSION_ID="13"
ID=debian
Python 3.13.5
=== 1. bearconfig check profile:server ===
server (version 1)
  packages: 14 native, 0 aur, 0 remove
  defaults: shell=fish
  services: 3 enable, 0 disable, 0 user
ok
=== 2. bearconfig apply profile:server --dry-run ===
Plan for server (from /repo/profiles/server.toml):

packages:
  + bat (apt)
  + btop (apt)
  + eza (apt)
  + fd-find (apt, from fd)
  + fzf (apt)
  + git (apt)
  + ripgrep (apt)
  + zoxide (apt)
  + fail2ban (apt)
  + htop (apt)
  + openssh-server (apt, from openssh)
  + rsync (apt)
  + tmux (apt)
  + ufw (apt)
defaults:
  unsupported here: omarchy-setup-beararchy-fish not found
services:
  unsupported here: systemctl not found

=== 3. bearconfig apply profile:server --yes (real apply in throwaway container) ===
Plan for server (from /repo/profiles/server.toml):

packages:
  + bat (apt)
  + btop (apt)
  + eza (apt)
  + fd-find (apt, from fd)
  + fzf (apt)
  + git (apt)
  + ripgrep (apt)
  + zoxide (apt)
  + fail2ban (apt)
  + htop (apt)
  + openssh-server (apt, from openssh)
  + rsync (apt)
  + tmux (apt)
  + ufw (apt)
defaults:
  unsupported here: omarchy-setup-beararchy-fish not found
services:
  unsupported here: systemctl not found

ok: + bat (apt)
ok: + btop (apt)
ok: + eza (apt)
ok: + fd-find (apt, from fd)
ok: + fzf (apt)
ok: + git (apt)
ok: + ripgrep (apt)
ok: + zoxide (apt)
ok: + fail2ban (apt)
ok: + htop (apt)
ok: + openssh-server (apt, from openssh)
ok: + rsync (apt)
ok: + tmux (apt)
ok: + ufw (apt)
Applied.
=== 4. bearconfig apply profile:server --only packages --dry-run (idempotency re-check) ===
Nothing to do.
=== 5. dpkg-query verification ===
bat	install ok installed
btop	install ok installed
eza	install ok installed
fail2ban	install ok installed
fd-find	install ok installed
fzf	install ok installed
git	install ok installed
htop	install ok installed
openssh-server	install ok installed
ripgrep	install ok installed
rsync	install ok installed
tmux	install ok installed
ufw	install ok installed
zoxide	install ok installed
```

## What is unverified

- Live Arch/Omarchy host run (`pacman` backend against real `omarchy-pkg-*` helpers and `./test/cli` / `./test/shell`, which require Arch/gawk and Omarchy): not run here because this host is Debian 13 (`mawk`, no `pacman`). `PacmanBackend` logic is byte-for-byte unchanged and covered by unit tests.
- Live systemd Debian 13 VM/host run of `[services]` (`sshd.service`, `systemd-timesyncd.service`, `ufw.service`): the Docker `debian:13` container has no running PID 1 systemd, and `services` was intentionally left unchanged per spec. (Note from an earlier container run: installing `openssh-server`/`ufw`/`fail2ban` pulled in `systemctl` with `sshd.service` and `ufw.service` enabled, leaving `systemd-timesyncd.service` unenabled because `systemd-timesyncd` is a separate package on Debian 13.)
- Non-root `sudo apt-get` execution on a live Debian box (verified via unit test argvs and `DEBIAN_FRONTEND=noninteractive` env passing; container ran as root).

## Open questions / follow-ups

- On Debian 13, `systemd-timesyncd.service` lives in the `systemd-timesyncd` package (not preinstalled in minimal images) and `openssh-server` exposes `ssh.service` with `Alias=sshd.service`. On a live systemd Debian server, should `profiles/server.toml` or a future Debian service map note `systemd-timesyncd`, and should `plan_services` / `plan_system` also omit `sudo` when running as root (`uid 0`)?
- On Debian, `bat` installs its binary as `batcat` and `fd-find` installs `fdfind` (standard Debian naming). Shell aliases or user symlinks are out of scope for the package backend itself.
- `sudo` resets environment variables by default (`env_reset`), so for non-root users `DEBIAN_FRONTEND=noninteractive` passed via subprocess `env` may be stripped by `sudo` unless `sudo` is invoked with `env DEBIAN_FRONTEND=noninteractive` or configured in sudoers.
