# RESULT: `omarchy remote on|off|status`

Implemented on branch `vibe-remote-toggle`, commit-only (no push, no merge), per `specs/COMMON.md` and `specs/remote-toggle/spec.md`.

## What changed

- `bin/omarchy-remote` (new, executable): the command. `on` installs openssh if the package is missing (plus `ssh-keygen -A` for host keys, no key or auth handling), runs `sudo systemctl enable sshd.service` + `sudo systemctl reload-or-restart sshd.service`, then opens UFW for SSH from the private networks only — `sudo ufw allow in proto tcp from <cidr> to any port 22 comment "omarchy-remote"` for `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16` — and `sudo ufw reload`. `off` mirrors it: `sudo systemctl disable --now sshd.service`, then `sudo ufw --force delete allow in proto tcp from <cidr> to any port 22` for the same three CIDRs and a reload. Nothing is ever opened beyond RFC1918, so the internet can never reach the port. `status` needs no sudo: it prints whether remote access is on (sshd enabled and running), the firewall policy, the private-network interfaces and addresses that can reach the machine (Tailscale's 100.x stays out of that list), and whether Tailscale is up (via `omarchy-runs-tailscale`; Tailscale itself is untouched, it stays `omarchy-setup-tailscale`'s business). The rule set and command shapes follow the existing `omarchy-install-service-sunshine` / `omarchy-remove-service-sunshine` and `omarchy-setup-security-sshd` / `omarchy-remove-security-sshd` pairs.
- `default/omarchy/omarchy-menu.jsonc`: `setup.security.remote-on` / `setup.security.remote-off` under Setup > Security, right after SSHD — an on/off pair with complementary `when` guards on `systemctl is-enabled/is-active sshd`, actions through `omarchy-launch-floating-terminal-with-presentation` (they need a sudo password prompt), like the neighbouring security rows.
- `default/i18n/en/menu.json`: labels for the two new rows (the i18n test requires the English menu catalog to mirror the menu definition).
- `default/i18n/en/cli.json`: 20 `remote.*` keys for every user-facing string the command prints (English only, as the spec allows; the sync workflow handles other languages).
- `bin/omarchy`: `GROUP_DESCRIPTIONS[remote]="Remote SSH access from the local network"`, so `omarchy --help` lists the group. Router gives `omarchy remote on|off|status`.
- `test/shell.d/remote-toggle-test.sh` (new): the acceptance test.

## Commands run, with real results

The dev box is Debian 13 (not an Omarchy machine): no ufw, no lua, no gawk (awk is mawk), no Wayland compositor. Real outputs below; nothing here was invented.

Acceptance test — `bash test/shell.d/remote-toggle-test.sh` (exit 0, stubbed `systemctl`/`ufw`/`sudo`/`ip`/package helpers; the exact privileged command sequence is asserted for on, off, status, plus both ufw-missing branches, the openssh-missing branch, and idempotence of on and off):

```
ok - on enables sshd and opens ufw for the private networks only
ok - on is idempotent
ok - on installs openssh and its host keys before enabling sshd
ok - on skips the firewall when ufw is missing
ok - off disables sshd and removes the local-network firewall rules
ok - off is idempotent
ok - off skips the firewall when ufw is missing
ok - status reports on with the local interfaces and Tailscale up
ok - status reports off plainly
ok - status reports a stopped sshd
ok - an unknown action prints the usage and changes nothing
```

The exact on/off sequences it asserts (whole log compared, order included):

```
sudo systemctl enable sshd.service
sudo systemctl reload-or-restart sshd.service
sudo ufw allow in proto tcp from 10.0.0.0/8 to any port 22 comment omarchy-remote
sudo ufw allow in proto tcp from 172.16.0.0/12 to any port 22 comment omarchy-remote
sudo ufw allow in proto tcp from 192.168.0.0/16 to any port 22 comment omarchy-remote
sudo ufw reload
```

```
sudo systemctl disable --now sshd.service
sudo ufw --force delete allow in proto tcp from 10.0.0.0/8 to any port 22
sudo ufw --force delete allow in proto tcp from 172.16.0.0/12 to any port 22
sudo ufw --force delete allow in proto tcp from 192.168.0.0/16 to any port 22
sudo ufw reload
```

and for `status` (everything on, fixture interfaces `wlp1s0 192.168.1.50/24`, `tailscale0 100.101.102.103/32`, `enp3s0 172.20.10.2/24`):

```
Remote access: on
SSH server: enabled and running
Firewall: local network only (10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16)
Reachable from the local network:
  wlp1s0: 192.168.1.50/24
  enp3s0: 172.20.10.2/24
Tailscale: up
```

Neighbouring suites (each whole output written to a log first, per `agents/UPSTREAM-AGENTS.md`):

| Command | Exit | Result |
|---|---|---|
| `bash test/shell.d/remote-toggle-test.sh` | 0 | 11 ok |
| `bash test/shell.d/i18n-test.sh` | 0 | 417 ok — includes "English menu catalog mirrors the menu definition", "every cli catalog key is referenced", "every referenced cli key exists" |
| `bash test/shell.d/menu-guards-test.sh` | 0 | 27 ok |
| `bash test/shell.d/toggle-test.sh` | 0 | 16 ok |
| `bash test/shell.d/menu-images-test.sh` | 0 | 16 ok |
| `bash test/shell.d/menu-guard-budget-test.sh` | 0 | "every shipped menu guard runs within 265ms alone (slowest 39ms)" — covers the two new guards |
| `bash test/shell.d/menu-open-budget-test.sh` | 0 | skipped: "no Wayland compositor" |
| `bash test/shell.d/menu-test.sh` | 1 | pre-existing failure, see below |
| `bash test/shell.d/keybindings-menu-test.sh` | 1 | `not ok - required command is available: lua` — no lua on this box |
| `./test/cli` | 1 | mawk cannot run its gawk program ("awk: line 77: syntax error"), see below |
| `git diff --check` | 0 | no whitespace errors |
| `bash -n bin/omarchy bin/omarchy-remote test/shell.d/remote-toggle-test.sh` | 0 | syntax ok |
| `./bin/omarchy remote --help` | 0 | renders `omarchy remote on/off/status` with the subcommand summaries and `Binary: omarchy-remote`; the single-file metadata path is pure Bash, so it works here |

`bash test/shell.d/menu-test.sh` fails the same way on the base commit (verified in a scratch worktree at HEAD before my changes): `TypeError: Cannot read properties of undefined (reading 'label')` at `MenuModel.js:423` under Node 20.19.2. It is not caused by this change; per the house testing rules it is reported, not fixed here.

## Unverified

- `bash test/shell.d/keybindings-menu-test.sh`: needs `lua` (and `xkbcli`), absent on this Debian box. UNVERIFIED (needs omarchy box).
- `./test/cli` and `omarchy commands --check`: the batch metadata scan in `bin/omarchy` is a gawk program (`match($0, /re/, m)`, `BEGINFILE`/`ENDFILE`); Debian's mawk fails it, so the full suite and the batch lint scanned "0 commands" here. The Bash single-file path did parse `omarchy-remote`'s metadata correctly (`omarchy remote --help` above). UNVERIFIED (needs omarchy box): full `./test/cli` pass.
- `bash test/shell.d/menu-plugin-test.sh` exits 127 here (`omarchy-i18n: command not found` inside `omarchy-menu-plugin` under this harness); unrelated to this change (plugins, not menu rows), not investigated further.
- Real-machine behaviour (sudo password prompt, ufw's own output, actual `ip` output): stubbed in tests, not exercised here; the dev box has no ufw and no systemd sshd unit to drive.

## Open questions

- `status` reports the firewall as what `on` manages (private networks) or that ufw is missing; it does not parse live `ufw status` output. If someone hand-deletes the rules behind the toggle's back, status still shows the toggle's policy. Parsing `ufw status` was skipped because its exact column format could not be verified without a ufw machine, and a guessed format would have made the test assert against fiction.
- The menu rows live under Setup > Security next to SSHD. Trigger > Toggle would also have matched the "same way other toggles are" phrasing; Security was chosen because the rows need the sudo terminal wrapper and sit beside the SSHD entry that installs the server.
- `on` deliberately does not touch keys, password auth, or hardening — `omarchy-setup-security-sshd` keeps that job, and the spec says a later spec handles the agent user.
