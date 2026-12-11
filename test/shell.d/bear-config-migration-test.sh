#!/bin/bash

set -euo pipefail

source "$(dirname "$0")/base-test.sh"

test_tmp=$(mktemp -d)
trap 'rm -rf "$test_tmp"' EXIT

cmd="$ROOT/bin/omarchy-migrate-bear-config"

# Runs the command against $1 as HOME. base-test.sh already unsets
# XDG_CONFIG_HOME, so the config base resolves to $HOME/.config.
run_cmd() {
  HOME="$1" "$cmd"
}

# Old config only: it moves, content intact, with a note.
home="$test_tmp/old-only"
mkdir -p "$home/.config/bear"
echo old-prompt >"$home/.config/bear/prompts.md"
out=$(run_cmd "$home")
[[ -f $home/.config/bearcub/prompts.md ]] || fail "old config moves to bearcub"
[[ ! -e $home/.config/bear ]] || fail "old dir is gone after the move"
[[ $(cat "$home/.config/bearcub/prompts.md") == "old-prompt" ]] || fail "moved content survives"
[[ $out == *"Moved"* ]] || fail "the move leaves a note"
pass "old only: moved to bearcub with a note"

# Both present: the new config stays untouched, the old one becomes a dated
# backup, and the note says where it went.
home="$test_tmp/both"
mkdir -p "$home/.config/bear" "$home/.config/bearcub"
echo old-prompt >"$home/.config/bear/old.txt"
echo new-prompt >"$home/.config/bearcub/new.txt"
out=$(run_cmd "$home")
[[ $(cat "$home/.config/bearcub/new.txt") == "new-prompt" ]] || fail "new config is not touched"
[[ ! -e $home/.config/bear ]] || fail "old dir no longer shadows the new one"
shopt -s nullglob
backups=("$home/.config"/bear.backup.*)
shopt -u nullglob
(( ${#backups[@]} == 1 )) || fail "exactly one backup is kept"
[[ -f ${backups[0]}/old.txt ]] || fail "backup keeps the old content"
[[ $(cat "${backups[0]}/old.txt") == "old-prompt" ]] || fail "backup content is the old one's"
[[ $out == *"bear.backup."* ]] || fail "the note names the backup"
pass "both present: nothing destroyed, note printed"

# Neither present: a no-op that creates nothing and says nothing.
home="$test_tmp/neither"
mkdir -p "$home/.config"
out=$(run_cmd "$home")
[[ -z $out ]] || fail "nothing to say when there is nothing to move"
[[ ! -e $home/.config/bear && ! -e $home/.config/bearcub ]] || fail "no dirs appear from nothing"
pass "neither present: no-op"

# Running twice changes nothing the second time.
home="$test_tmp/twice"
mkdir -p "$home/.config/bear"
echo old-prompt >"$home/.config/bear/prompts.md"
run_cmd "$home" >/dev/null
out=$(run_cmd "$home")
[[ -z $out ]] || fail "second run is quiet"
[[ -f $home/.config/bearcub/prompts.md ]] || fail "content is stable across runs"
[[ $(cat "$home/.config/bearcub/prompts.md") == "old-prompt" ]] || fail "content survives both runs"
pass "run twice: second run is a no-op"

# XDG_CONFIG_HOME is honored the way bearcub resolves its config dir.
home="$test_tmp/xdg"
xdg="$test_tmp/xdg-config"
mkdir -p "$xdg/bear"
echo old-prompt >"$xdg/bear/prompts.md"
HOME="$home" XDG_CONFIG_HOME="$xdg" "$cmd" >/dev/null
[[ -f $xdg/bearcub/prompts.md ]] || fail "moves inside XDG_CONFIG_HOME too"
[[ ! -e $xdg/bear ]] || fail "old dir gone inside XDG_CONFIG_HOME"
pass "XDG_CONFIG_HOME: the move follows the base dir"
