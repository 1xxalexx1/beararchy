# Profiles (and the server profile)

## Goal
Ship named, reusable `bearconfig` profiles, so a machine can be set up with `bearconfig apply profile:dev` instead of a hand-written file.

## Command surface
- `bearconfig profiles` lists shipped profiles (name + one-line description from a `description = "..."` top-level key; add that optional key to the schema) and user profiles in `~/.config/beararchy/profiles/`.
- `bearconfig apply|check profile:<name>` resolves `<name>` to `~/.config/beararchy/profiles/<name>.toml` first, then `$OMARCHY_PATH/profiles/<name>.toml`. Unknown name: error listing available names, exit 2.
- `bearconfig apply` / `check` keep accepting plain paths.
- Profiles may `include` each other (existing mechanism); `include = ["profile:base"]` must also work.

## Shipped profiles (in `profiles/`)
- `base.toml`: shell=fish, a few essentials (git, ripgrep, fd, bat, eza, zoxide, fzf, btop), no desktop choices.
- `dev.toml`: includes base; adds mise/uv/docker/lazygit/neovim style dev tools that already exist in `install/omarchy-base.packages` or are standard Arch packages; tools section installs nothing proprietary by default.
- `minimal.toml`: base only plus nothing else; documents how to build on it.
- `server.toml`: headless. Includes base; no desktop/theme/defaults sections; enables `sshd.service`, `ufw.service`, `systemd-timesyncd.service`; packages: openssh, ufw, fail2ban, tmux, htop, rsync. States in `description` that it targets a headless Arch install. Sections that need a desktop must report "unsupported here" (not fail) if the machine has no Hyprland session; verify the existing handlers already behave that way and fix them if not.
- Keep `profiles/example.toml` as is.

## Tests and docs
- `python3 -m unittest discover test/bearconfig` must stay green; add tests for name resolution (user dir wins over shipped, unknown name error, `profile:` includes, `profiles` listing) and that every shipped profile passes `check` and has a description.
- Document in `docs/bearconfig.md`: the `profile:` syntax, shipped profiles table, how to write your own, how the server profile differs, and a short "debian port" note: not implemented, bearconfig's `packages` section would need a pacman-vs-apt backend; list the helpers that call pacman directly as a pointer for future work. Do not implement a Debian backend.
- Do not change existing `omarchy-*` scripts, the ISO repo or other repos.

## Done when
All unit tests pass, every shipped profile passes `bearconfig check`, `--help` for each command exits 0, `git diff --check` is clean, and `specs/profiles/RESULT.md` records real outputs and anything unverified.
