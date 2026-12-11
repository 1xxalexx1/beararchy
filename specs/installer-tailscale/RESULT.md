# installer-tailscale: result

Branch: `worktree-agent-a5b0af89ceb4fd304` (fast-forwarded to `main` first, since the spec was missing).

## What changed

- `bin/omarchy-setup-remote-agent`: refuses unless `tailscale status` and `tailscale ip -4` succeed; refuses if user `agent` exists; creates `agent` (no sudo); second, separate sudo question (default No, `--sudo`/`--no-sudo`); Tailscale SSH (default) or sshd bound to the tailnet IP (`--ssh=sshd`, public key only); ufw `allow in on tailscale0 to any port 22 proto tcp` only; prints what is reachable and the undo command. `--authkey*` is rejected without echoing the value.
- `bin/omarchy-remote-agent-remove`: reads the state file and undoes only what was recorded, in reverse; keeps the state file if a step fails.
- State file `/var/lib/omarchy/remote-agent.state` (key=value, no secrets), written step by step.
- `bin/bearconfig`: new `[remote]` section (`mode` = tailscale|off, `sudo` = no|limited; `sshd` rejected since its key needs a prompt), plan/capture/describe support, `tskey-`/`authkey`/`auth-key` added to the secret denylist, `State.remote_agent_record()`.
- `docs/remote-agent.md`, a row in `docs/bearconfig.md`.
- Tests: `test/shell.d/remote-agent-test.sh`, `test/bearconfig/test_remote.py`.

## Commands run

```
$ bash test/shell.d/remote-agent-test.sh
ok - setup refuses to run when Tailscale is down, changing nothing
ok - setup refuses to take over an existing 'agent' user
ok - setup rejects auth keys and never echoes them
ok - default setup runs exactly the expected commands
ok - state file records exactly what was done; no sudo by default
ok - output says what is reachable and how to undo
ok - setup refuses to run twice
ok - removal undoes exactly what was recorded and deletes the state file
ok - removal with no state file does nothing
ok - removal leaves Tailscale SSH on when it was on before
ok - sshd mode: tailnet-only listen address, validated limited sudo, public key only
ok - removal of sshd mode restores sshd and removes sudoers, config and user
ok - a private key is refused before anything changes
ok - no key-shaped string in fixtures, logs, scripts or docs

$ python3 -m unittest discover test/bearconfig
Ran 166 tests in 3.823s
OK          (156 existing + 10 new)
```

`bash -n` passes on both new scripts.

## Unverified

- Nothing ran against a real Tailscale, ufw, sshd, useradd or sudoers: all were stubs. `tailscale debug prefs` output format (`"RunSSH": true|false`) is assumed; if it differs, removal conservatively leaves Tailscale SSH on and says so.
- `ufw delete` of a rule added with a comment is assumed to match without the comment.
- `./test/cli` could not run here: this box has mawk, and the router awk script needs gawk (`awk: syntax error` before reaching anything of mine; only 4 checks printed ok). The `omarchy:summary` headers and `#!/bin/bash` shebangs were added by hand but the lint itself did not run.
- The full `./test/shell` suite was not run, only the new file. The new test is not marked compositor-dependent.
- `shellcheck` is not installed.
- `gum` is not installed here, so the interactive prompts (sudo question, SSH choice, key prompt) were not exercised.

## Open questions

- The limited sudo command list (`systemctl status|restart *`, `journalctl --no-pager *`, `pacman -Syu`) is my choice; wildcard args are escapable, documented as not a sandbox.
- `--ssh=sshd` rebinds sshd to the tailnet IP for everyone (LAN SSH stops working). Documented; the spec asked for tailnet-restricted sshd.
- Not wired into `omarchy-setup-tailscale` or any menu; the spec did not ask for it.
