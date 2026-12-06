# Contributing to Beararchy

Beararchy is a fork of [Omarchy](https://omarchy.org) (upstream: [omacom/omarchy](https://github.com/omacom/omarchy)). Read `AGENTS.md` before changing anything; it is the source of truth for what this fork is and is not.

## Checks

There is no build step. Checks that run anywhere:

```bash
bash -n bin/<script>          # syntax-check any bash script you touched
git diff --check              # whitespace errors
for f in default/i18n/en/*.json; do jq . "$f" >/dev/null || echo "$f broken"; done
```

The real test suites (`./test/cli`, `./test/shell`, `./test/all`) need Linux with Omarchy installed; upstream runs them inside a bootable Omarchy VM (see `.github/workflows/test.yml` and `test/ci-vm`). They cannot run on macOS or a plain CI runner, so report honestly what you ran and what you did not. GitHub CI here only lints (`.github/workflows/cli-tests.yml`).

## Rename policy

Short version: change only text a human reads on screen. Never rename commands (`omarchy-*`), env vars (`OMARCHY_*`), paths (`/usr/share/omarchy`, `~/.config/omarchy`), package names, URLs, app ids, D-Bus names, or i18n JSON keys. Upstream's packages and hooks look these up literally; renaming one breaks updates. Full rules and the rationale are in `AGENTS.md` section 3.

## Commit style

One commit per logical change, message format:

```text
beararchy: <area> <short description>
```

No force-pushes, no history rewrites.

## Where issues go

Beararchy-specific problems (branding, removed apps, the fork's own scripts and workflows): open an issue on this repository. Anything that is really an Omarchy bug or feature request (upstream shell code, Hyprland config, themes, the installer itself): report it upstream at [omacom/omarchy](https://github.com/omacom/omarchy/issues) so the fix flows back here with the next sync.
