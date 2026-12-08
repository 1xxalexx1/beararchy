# Beararchy TODO

## Next up

1. **Night shift and dawn report.** One keybind starts hibernation: theme crossfades to a night palette, lock screen shows a sleeping bear, power drops to saver, and the bearcub conductor keeps working on queued specs. In the morning a dawn screen lists what got done, what waits on you, and the review verdicts. Ties conductor, themes and power into one demo.
2. **The tower HUD.** Each running agent is a small familiar in a lit tower window on the wallpaper or bar: lit = working, dim = idle, red = waiting for approval. Reads the conductor's run directories (`.bearcub/runs/`).
3. **Ask the tower.** Super+Space, type "install blender" or "make the bar bigger"; an agent proposes a `bearconfig` plan, shows the diff, applies only after confirmation.
4. **Installer Tailscale setup, so a remote agent can get in right away.** Opt-in step in the installer (and in `bearconfig`, `[remote]` section): join the tailnet and enable Tailscale SSH so an agent on another machine can connect after first boot.
   - Never bake an auth key into the ISO. Ask for one at install time or at first login (an ephemeral, tagged, pre-approved key is the safe kind), and keep it out of logs and `bearconfig capture`.
   - Decide who the agent is on the box: a dedicated unprivileged user plus an ACL tag, with sudo only if the owner grants it; off by default.
   - First boot should say plainly when remote access is on, and `omarchy remote off` should undo it.
   - Check that the installer's firewall default (ufw default-deny, found in the VM test) lets only the tailnet interface in.

## Carried over

- Rebrand leftovers: installer says "Installed Omarchy", boot splash and disk-unlock screen show OMARCHY, tagline says "by DHH".
- Own package recipe so the ISO's packaged runtime ships `bear/` and `profiles/` (today the first-login setup clones them).
- Migrate `~/.config/bear` to `~/.config/bearcub`; README pass for the rename; dismiss the secret-scanning alert on bearcub.
- Test debt: `provision-owner-keyboard-test.sh` (fails, also hangs the runner), `factory-reset-dispatch`, `update-stay-awake-security` two-UID probe.
- ISO stick did not boot on the author's desktop (ASUS-style firmware, Secure Boot off, CSM off): the firmware listed the stick's UEFI entry but fell through to the next boot entry. The ISO's `BOOTX64.EFI` is an 8 MB GRUB image; find out why it is rejected (a plain systemd-boot ESP would be a candidate). Workaround that worked: a one-off CachyOS GRUB entry that boots the ISO's kernel directly.
- Verify on real hardware: SUPER+RETURN opens Herdr Desktop (no GPU in the VM), the ISO on an NVIDIA machine.
- Agent workspace: open a bearcub pane for the conductor's primary run (needs IPC into a running instance).
- Debian server port: needs an apt backend in `bearconfig` packages; spec first.
- Seasons theme and Dens (shareable profiles with preview cards, remote includes).
