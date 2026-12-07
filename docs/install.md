# Installing Beararchy

Beararchy is installed on top of an existing Omarchy system. The Beararchy ISO is still stock Omarchy underneath; it will not install Beararchy by itself yet.

## What switching does

Switching with `omarchy-channel-set dev` links the system to a git checkout of this repository in `~/omarchy` (`/etc/omarchy.conf` gets `OMARCHY_PATH`), and `omarchy update` then runs `git pull` on it, a pacman update, and the new migrations. The runtime packages (`omarchy-dev`, `omarchy-settings-dev`, the hardware and font packages) keep coming from Omarchy's package repository; the scripts, menus, defaults and shell code come from this repository.

There is no Beararchy package repository, so Beararchy always runs in dev mode. Switching to `stable`, `rc` or `edge` puts upstream Omarchy back.

## Switch an existing Omarchy machine
1. Take a snapshot: `omarchy-snapshot create`.
1. Take a snapshot and read what is about to change: `omarchy-snapshot create`, then skim `bin/beararchy-upstream-sync --help` and the migrations in `migrations/` newer than your install.
2. Clone this repository to `~/omarchy` and switch with the checkout's own copy of the script. Do not run the installed `omarchy-channel-set` first: that is Omarchy's copy and it clones upstream Omarchy.

   ```bash
   git clone https://github.com/1xxalexx1/beararchy.git ~/omarchy
   ~/omarchy/bin/omarchy-channel-set dev
   ```

3. Let it update and reboot when it asks.
4. The update's fish migration makes fish your login shell (it needs passwordless sudo or asks for your password). To skip it, `chsh -s /bin/bash` afterwards; `omarchy-setup-beararchy-fish` runs it again.
5. Optional: capture the machine and start managing it as a file: `bearconfig capture ~/beararchy.toml`, then `bearconfig check ~/beararchy.toml`.

## Go back

`omarchy-channel-set stable` (or `edge`) switches to upstream Omarchy again; `omarchy-dev-unlink` removes the link. Snapper snapshots from step 1 cover everything else; restore one with `omarchy-snapshot restore`.

## Things that behave differently

- Web-app launchers, Basecamp and HEY are gone; Zen is the default browser; Chrome is not offered.
- Existing web apps you installed stay until you remove them.
- Per-machine changes you make to `~/omarchy` are yours to keep clean; `omarchy update` fast-forwards the checkout and stops if it cannot.
