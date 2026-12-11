# Remote agent access

For the owner who wants an AI agent on another machine to reach this one over
Tailscale. It is opt-in and builds on the Tailscale prompt that
`omarchy-setup-tailscale` already shows: Tailscale must be up first.

    omarchy-setup-remote-agent            # asks; defaults are Tailscale SSH, no sudo
    omarchy-setup-remote-agent --ssh=tailscale --no-sudo --yes
    omarchy-remote-agent-remove           # undo exactly what was done

## What setup does, in order

1. Refuses unless `tailscale status` succeeds and a Tailscale IPv4 address
   exists. Nothing is changed before this passes.
2. Refuses if a user named `agent` already exists (it will not take one over).
3. Creates the unprivileged user `agent` (`useradd --create-home`, no password,
   no groups). It has no sudo.
4. Only if you answer the separate second question (default No, or `--sudo`):
   writes `/etc/sudoers.d/omarchy-remote-agent`, validated with `visudo -cf`,
   allowing `systemctl status *`, `systemctl restart *`,
   `journalctl --no-pager *` and `pacman -Syu` without a password. The
   wildcard arguments make this a convenience grant, not a sandbox.
5. Connection, one of:
   - `--ssh=tailscale` (default): `tailscale set --ssh`. Who may connect is
     decided by your tailnet ACLs.
   - `--ssh=sshd`: authorizes one SSH **public** key for `agent`, writes
     `/etc/ssh/sshd_config.d/60-omarchy-remote-agent.conf` with
     `ListenAddress <tailnet IPv4>` and password logins off for `agent`, then
     enables and reloads sshd. This changes where sshd listens for everyone,
     so other devices on your LAN can no longer SSH in.
6. If ufw is installed: `ufw allow in on tailscale0 to any port 22 proto tcp`.
   Nothing else is opened. A pre-existing broader SSH rule is reported, never
   touched.
7. Prints what is now reachable and how to undo it.

## Removal

Every step is written to `/var/lib/omarchy/remote-agent.state` as it happens
(plain `key=value`, mode 644, no secrets, no key material). Removal reads that
file and undoes only what is recorded, in reverse: firewall rule, Tailscale SSH
(turned back off only if it was seen off before; if that could not be
determined it is left on and you are told the command), sshd config (sshd
reloaded if it was enabled before, otherwise disabled), sudoers file, and the
user with its home directory. If a step fails the state file is kept so you can
run it again. With no state file it does nothing.

## Keys

No Tailscale auth key is accepted anywhere: `--authkey` is rejected and its
value never echoed, because Tailscale has to be up already. The only key the
script takes is an SSH public key for `--ssh=sshd`, passed with `--key=` or
typed at a prompt; a private key is refused. Nothing is written to any log or
state file. `bearconfig` never captures one either (`tskey-`, `authkey` and
`auth-key` are in its secret denylist).

## bearconfig

```toml
[remote]
mode = "tailscale"   # or "off"; "sshd" is rejected because its key needs a prompt
sudo = "limited"     # "no" (default) or "limited"
```

`bearconfig apply` runs `omarchy-setup-remote-agent --ssh=tailscale
--no-sudo|--sudo --yes` when the state file is absent, and
`omarchy-remote-agent-remove --yes` for `mode = "off"` when it exists. If
Tailscale is down the script refuses and the step is reported as failed.
`capture` records `mode` and `sudo` only for Tailscale SSH setups.

## Tests

`test/shell.d/remote-agent-test.sh` stubs `tailscale`, `ufw`, `useradd`,
`userdel`, `systemctl`, `visudo`, `sshd` and friends and checks the exact
commands, the state file, the refusal when Tailscale is down and the exact
removal. `python3 -m unittest discover test/bearconfig` covers `[remote]`.
