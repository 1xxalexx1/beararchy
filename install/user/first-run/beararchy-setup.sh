#!/bin/bash
# Beararchy's opinionated setup (agent CLIs, Zen, Herdr Desktop, fish, Neovim).
# An ISO install starts with every migration already marked done, so the
# migration that applies this on a switched machine never runs there; this does
# it once on first login. It downloads, so it waits for a network, and it opens
# a visible terminal because some steps ask for the sudo password.

omarchy-done check beararchy-setup && exit 0

if ! curl -fsS --max-time 10 -o /dev/null https://github.com; then
  echo "No network yet; Beararchy setup will run at the next login."
  exit 0
fi

# omarchy-setup-beararchy marks beararchy-setup done itself once every step passed.
omarchy-launch-floating-terminal-with-presentation omarchy-setup-beararchy
