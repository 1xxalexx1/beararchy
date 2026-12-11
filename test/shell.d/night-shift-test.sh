#!/bin/bash

set -euo pipefail

source "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/base-test.sh"

night="$ROOT/bin/omarchy-night-shift"

test_tmp=$(mktemp -d)
trap 'rm -rf "$test_tmp"' EXIT

export HOME="$test_tmp/home"
export OMARCHY_NIGHT_SHIFT_STATE_DIR="$HOME/.local/state/omarchy/night-shift"
export OMARCHY_NIGHT_SHIFT_NO_BACKGROUND=1
export OMARCHY_NIGHT_SHIFT_PROJECT="$test_tmp/project"
export CALLS="$test_tmp/calls.log"
export FAKE_PROFILE="$test_tmp/profile"
mkdir -p "$HOME/.local/state/omarchy/current" "$HOME/.local/state/omarchy/indicators" "$OMARCHY_NIGHT_SHIFT_PROJECT"
printf 'tokyo-night' >"$HOME/.local/state/omarchy/current/theme.name"
printf 'balanced\n' >"$FAKE_PROFILE"

# Stubs for every external command the script calls.
bin="$test_tmp/bin"
mkdir -p "$bin"
stub() {
  printf '#!/bin/bash\n%s\n' "$2" >"$bin/$1"
  chmod +x "$bin/$1"
}
stub omarchy-theme-set 'echo "theme-set $*" >>"$CALLS"; printf "%s" "$1" >"$HOME/.local/state/omarchy/current/theme.name"'
stub powerprofilesctl 'if [[ $1 == get ]]; then cat "$FAKE_PROFILE"; else echo "profile $*" >>"$CALLS"; echo "$2" >"$FAKE_PROFILE"; fi'
stub omarchy-toggle-idle 'echo "idle $*" >>"$CALLS"; case $1 in stay-awake) touch "$HOME/.local/state/omarchy/indicators/stay-awake";; allow-idle) rm -f "$HOME/.local/state/omarchy/indicators/stay-awake";; esac'
stub omarchy-system-lock 'echo "lock" >>"$CALLS"'
stub omarchy-notification-send 'echo "notify $1 | $2" >>"$CALLS"'
stub omarchy-shell 'echo "shell $*" >>"$CALLS"'
stub bearcub 'echo "bearcub $*" >>"$CALLS"'
export PATH="$bin:$ROOT/bin:$PATH"

reset_calls() { : >"$CALLS"; }
reset_calls

current_theme() { cat "$HOME/.local/state/omarchy/current/theme.name"; }

# on: records state, applies the night changes, locks last
"$night" on >"$test_tmp/on.out"
grep -q '^active=1$' "$OMARCHY_NIGHT_SHIFT_STATE_DIR/state.env" || fail "on records an active state"
grep -q '^orig_theme=tokyo-night$' "$OMARCHY_NIGHT_SHIFT_STATE_DIR/state.env" || fail "on records the original theme"
grep -q '^orig_profile=balanced$' "$OMARCHY_NIGHT_SHIFT_STATE_DIR/state.env" || fail "on records the original power profile"
[[ $(current_theme) == beararchy-night ]] || fail "on switches to the night theme"
[[ $(<"$FAKE_PROFILE") == power-saver ]] || fail "on drops the power profile to saver"
[[ $(tail -n1 "$CALLS") == lock ]] || fail "on locks the screen last"
if grep -q '^idle' "$CALLS"; then fail "on with an empty queue leaves idle alone"; fi
pass "on records state, then applies the night changes"

# double on is safe: the originals are not overwritten with night values
reset_calls
"$night" on >"$test_tmp/on2.out"
grep -q 'already on' "$test_tmp/on2.out" || fail "a second on says it is already on"
[[ ! -s $CALLS ]] || fail "a second on changes nothing" "$(cat "$CALLS")"
grep -q '^orig_theme=tokyo-night$' "$OMARCHY_NIGHT_SHIFT_STATE_DIR/state.env" || fail "a second on keeps the original theme"
pass "double on is safe"

# off restores exactly, and with no bearcub runs the report is honest
"$night" off >"$test_tmp/off.out"
[[ $(current_theme) == tokyo-night ]] || fail "off restores the theme"
[[ $(<"$FAKE_PROFILE") == balanced ]] || fail "off restores the power profile"
grep -q '^active=0$' "$OMARCHY_NIGHT_SHIFT_STATE_DIR/state.env" || fail "off marks the night finished"
grep -q 'Nothing ran: no bearcub run directory' "$test_tmp/off.out" || fail "off with no run dirs reports that nothing ran" "$(cat "$test_tmp/off.out")"
grep -q 'notify Night shift report | Nothing ran' "$CALLS" || fail "off sends the dawn notification"
grep -q '^shell -q shell summon omarchy.dawn-report$' "$CALLS" || fail "off summons the dawn report panel" "$(cat "$CALLS")"
pass "off restores everything and an empty night is reported honestly"

# off when not on is a no-op
reset_calls
"$night" off >"$test_tmp/off2.out"
grep -q 'not on' "$test_tmp/off2.out" || fail "off when not on says so"
[[ ! -s $CALLS ]] || fail "off when not on changes nothing"
pass "off when not on does nothing"

# queued work holds idle off, runs bearcub, and off restores the stay-awake state
reset_calls
printf 'specs/alpha/spec.md\nspecs/beta/spec.md\n' | xargs "$night" queue >/dev/null
"$night" on >/dev/null
grep -q '^idle stay-awake' "$CALLS" || fail "queued work holds idle off"
grep -q 'bearcub conductor run specs/alpha/spec.md' "$CALLS" || fail "the worker runs the first queued spec"
grep -q 'bearcub conductor run specs/beta/spec.md' "$CALLS" || fail "the worker runs the second queued spec"
[[ -z $("$night" queue) ]] || fail "the queue is empty after the worker ran"
[[ ! -f $HOME/.local/state/omarchy/indicators/stay-awake ]] || fail "the worker releases the idle hold when the queue is empty"
"$night" off >/dev/null
[[ ! -f $HOME/.local/state/omarchy/indicators/stay-awake ]] || fail "off leaves stay-awake as it was"
pass "queued work holds idle off and runs bearcub"

# a stay-awake the user already had is left alone
touch "$HOME/.local/state/omarchy/indicators/stay-awake"
reset_calls
"$night" queue specs/gamma/spec.md >/dev/null
"$night" on >/dev/null
"$night" off >/dev/null
[[ -f $HOME/.local/state/omarchy/indicators/stay-awake ]] || fail "off keeps a stay-awake the user set before"
if grep -q '^idle allow-idle' "$CALLS"; then fail "night shift never releases a hold it did not take"; fi
rm -f "$HOME/.local/state/omarchy/indicators/stay-awake"
pass "a pre-existing stay-awake survives"

# crash then off: state was written first, then the machine is stranded in night mode
rm -rf "$OMARCHY_NIGHT_SHIFT_STATE_DIR"
mkdir -p "$OMARCHY_NIGHT_SHIFT_STATE_DIR"
printf 'tokyo-night' >"$HOME/.local/state/omarchy/current/theme.name"
printf 'balanced\n' >"$FAKE_PROFILE"
(
  # simulate `on` dying right after the theme change: state recorded, power not yet changed
  "$night" on >/dev/null
)
printf 'beararchy-night' >"$HOME/.local/state/omarchy/current/theme.name"
printf 'power-saver\n' >"$FAKE_PROFILE"
"$night" off >/dev/null
[[ $(current_theme) == tokyo-night ]] || fail "off after a crash restores the theme"
[[ $(<"$FAKE_PROFILE") == balanced ]] || fail "off after a crash restores the power profile"

# a state file written by a run that died before applying anything also restores
rm -rf "$OMARCHY_NIGHT_SHIFT_STATE_DIR"
mkdir -p "$OMARCHY_NIGHT_SHIFT_STATE_DIR"
printf 'active=1\norig_theme=nord\norig_profile=performance\norig_stay_awake=0\nstay_changed=0\nstarted_epoch=1\n' >"$OMARCHY_NIGHT_SHIFT_STATE_DIR/state.env"
printf 'beararchy-night' >"$HOME/.local/state/omarchy/current/theme.name"
"$night" off >/dev/null
[[ $(current_theme) == nord ]] || fail "off restores from a hand-left crash state"
[[ $(<"$FAKE_PROFILE") == performance ]] || fail "off restores the profile from a crash state"
pass "crash then off restores"

# report against a fixture in bearcub's real format (internal/conductor/runner.go runState)
rm -rf "$OMARCHY_NIGHT_SHIFT_STATE_DIR"
runs="$OMARCHY_NIGHT_SHIFT_PROJECT/.bearcub/runs"
mkdir -p "$runs/alpha-20261211-010000/opinions" "$runs/beta-20261211-020000" "$runs/gamma-20261211-030000" "$runs/old-20200101-000000"
cat >"$runs/alpha-20261211-010000/state.json" <<'EOF'
{"spec":"alpha","spec_path":"specs/alpha/spec.md","state":"done","phase":"done","branch":"conductor/alpha","worktree":"/w/alpha","base":"abc123","started_at":"2026-12-11T01:00:00.123456Z","ended_at":"2026-12-11T01:40:00Z","primary":{"harness":"claude","entry":1,"exit":0,"duration_ms":2400000,"log":"primary.log"},"reviewer":{"harness":"hermes","entry":1,"exit":0,"duration_ms":1000,"log":"review.log","out":"review.md","wrote":true},"panel":[{"harness":"vibe","entry":1,"exit":0,"duration_ms":1,"log":"x","out":"opinions/1-vibe.md","wrote":true}]}
EOF
printf '# Review\n\n**Verdict:** ship it after fixing the lint.\n' >"$runs/alpha-20261211-010000/review.md"
printf 'opinion\n' >"$runs/alpha-20261211-010000/opinions/1-vibe.md"
cat >"$runs/beta-20261211-020000/state.json" <<'EOF'
{"spec":"beta","spec_path":"specs/beta/spec.md","state":"failed","phase":"primary","branch":"conductor/beta","worktree":"/w/beta","base":"def456","started_at":"2026-12-11T02:00:00Z","ended_at":"2026-12-11T02:05:00Z","failed_role":"primary","failed_reason":"every primary entry failed"}
EOF
cat >"$runs/gamma-20261211-030000/state.json" <<'EOF'
{"spec":"gamma","spec_path":"specs/gamma/spec.md","state":"running","phase":"primary","branch":"conductor/gamma","worktree":"/w/gamma","base":"789","started_at":"2026-12-11T03:00:00Z"}
EOF
cat >"$runs/old-20200101-000000/state.json" <<'EOF'
{"spec":"old","spec_path":"specs/old/spec.md","state":"done","phase":"done","branch":"conductor/old","started_at":"2020-01-01T00:00:00Z","primary":{"harness":"claude","entry":1,"exit":0,"duration_ms":1,"log":"primary.log"}}
EOF
"$night" queue specs/delta/spec.md >/dev/null
report=$("$night" report --since 1700000000)
grep -q 'alpha-20261211-010000 (alpha) by claude: review: Verdict:\*\* ship it\|alpha-20261211-010000 (alpha) by claude: review:' <<<"$report" || fail "report lists the finished run with its review" "$report"
grep -q '1 panel opinion' <<<"$report" || fail "report counts panel opinions" "$report"
grep -q 'beta-20261211-020000 (beta): primary: every primary entry failed' <<<"$report" || fail "report lists the failed run and why" "$report"
grep -q 'gamma-20261211-030000 (gamma) is still running' <<<"$report" || fail "report lists the running run" "$report"
grep -q 'review and merge branch conductor/alpha' <<<"$report" || fail "report says what waits for the owner" "$report"
grep -q 'queued spec not started: specs/delta/spec.md' <<<"$report" || fail "report lists queued specs that never started" "$report"
if grep -q 'old-2020' <<<"$report"; then fail "report ignores runs from before the night"; fi
pass "report parses a bearcub run-dir fixture"

# a night with a run dir but nothing in the window
empty=$("$night" report --since 4000000000)
grep -q 'Nothing ran: no bearcub runs since the night started' <<<"$empty" || fail "report says nothing ran when the window is empty" "$empty"
pass "an empty window is reported as nothing ran"

# report --json: the same fixture as one object for the dawn panel
json=$("$night" report --json --since 1700000000)
jq -e . <<<"$json" >/dev/null || fail "report --json is valid JSON" "$json"
jq -e '.ran == 3 and (.finished | length) == 1 and (.failed | length) == 1 and (.running | length) == 1' <<<"$json" >/dev/null || fail "report --json counts finished, failed and running" "$json"
jq -e '.finished[0] | .run == "alpha-20261211-010000" and .spec == "alpha" and .branch == "conductor/alpha" and .by == "claude" and .panel == 1 and (.review | test("ship it"))' <<<"$json" >/dev/null || fail "report --json carries the finished run's fields" "$json"
jq -e '.failed[0].reason == "primary: every primary entry failed" and .running[0].spec == "gamma"' <<<"$json" >/dev/null || fail "report --json carries failed and running fields" "$json"
jq -e '(.waits | index("queued spec not started: specs/delta/spec.md")) != null and (.waits | index("review and merge branch conductor/alpha (run alpha-20261211-010000)")) != null' <<<"$json" >/dev/null || fail "report --json lists what waits for the owner" "$json"
if grep -q 'old-2020' <<<"$json"; then fail "report --json ignores runs from before the night"; fi
empty_json=$("$night" report --json --since 4000000000)
jq -e '.ran == 0 and .finished == [] and .failed == [] and .running == [] and (.waits | length) == 1' <<<"$empty_json" >/dev/null || fail "an empty window is an empty JSON report" "$empty_json"
[[ $("$night" report --json --since 4000000000 | wc -l) -gt 0 ]] || fail "report --json prints something"
pass "report --json mirrors the text report"

# the unlock watcher: waits for the lock, then the first unlock, then ends the night
rm -rf "$OMARCHY_NIGHT_SHIFT_STATE_DIR"
printf 'tokyo-night' >"$HOME/.local/state/omarchy/current/theme.name"
printf 'balanced\n' >"$FAKE_PROFILE"
"$night" on >/dev/null
printf '0\n' >"$test_tmp/lock-polls"
# polls: 1 unlocked (not locked yet), 2 locked, 3 locked, 4 unlocked
stub omarchy-hyprland-session-locked 'n=$(<"$test_tmp/lock-polls"); n=$((n + 1)); echo "$n" >"$test_tmp/lock-polls"; case $n in 2|3) exit 0 ;; *) exit 1 ;; esac'
sed -i "s|\$test_tmp|$test_tmp|g" "$bin/omarchy-hyprland-session-locked"
reset_calls
OMARCHY_NIGHT_SHIFT_POLL=0 "$night" watch >/dev/null
[[ $(current_theme) == tokyo-night ]] || fail "the first unlock restores the theme"
[[ $("$night" status | head -n1) == off ]] || fail "the first unlock ends the night" "$("$night" status)"
pass "the first unlock in the morning ends the night"
