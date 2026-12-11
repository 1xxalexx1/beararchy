#!/bin/bash

set -euo pipefail

source "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/base-test.sh"

require_command jq

status="$ROOT/bin/omarchy-tower-status"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

export HOME=$tmp/home
mkdir -p "$HOME"
# 2026-12-11T12:00:00Z
export OMARCHY_TOWER_NOW=1796990400

runs=$tmp/proj/.bearcub/runs

mkrun() {
  local name=$1 json=$2
  mkdir -p "$runs/$name"
  printf '%s\n' "$json" >"$runs/$name/state.json"
}

check() {
  local description=$1 filter=$2 out=$3
  jq -e "$filter" <<<"$out" >/dev/null || fail "$description" "$out"
  pass "$description"
}

# Missing and empty runs directories are an empty tower, not an error.
out=$("$status" "$tmp/nope")
check "missing runs dir gives no agents" '.agents == [] and .problems == [] and .counts.working == 0' "$out"
mkdir -p "$runs"
out=$("$status" "$runs")
check "empty runs dir gives no agents" '.agents == []' "$out"

# No arguments and nothing under ~/coding is still fine.
out=$("$status")
check "default lookup with nothing there gives no agents" '.agents == []' "$out"

mkrun alpha-1 '{"spec":"alpha","state":"running","phase":"primary","started_at":"2026-12-11T11:00:00Z"}'
printf 'old\n' >"$runs/alpha-1/primary.log"
mkrun beta-1 '{"spec":"beta","state":"done","phase":"panel","started_at":"2026-12-11T10:00:00.123456+01:00","primary":{"harness":"claude"}}'
printf 'summary\n' >"$runs/beta-1/summary.md"
mkrun gamma-1 '{"spec":"gamma","state":"failed","failed_role":"primary","failed_reason":"exit 1","started_at":"2026-12-11T09:00:00Z"}'
mkrun delta-1 '{"spec":"delta","state":"waiting","phase":"primary","started_at":"2026-12-11T08:00:00Z"}'
mkrun eps-1 '{"spec":"eps","state":"mystery","started_at":"2026-12-11T07:00:00Z"}'
mkrun old-1 '{"spec":"old","state":"done","started_at":"2026-12-01T07:00:00Z"}'
mkrun stuck-1 '{"spec":"stuck","state":"running","started_at":"2026-12-01T07:00:00Z"}'

out=$("$status" "$runs")
check "every state maps" '(.agents | map({(.spec): .state}) | add) == {alpha: "working", beta: "idle", gamma: "failed", delta: "waiting", eps: "unknown", stuck: "working"}' "$out"
check "counts match" '.counts == {working: 2, idle: 1, waiting: 1, stale: 0, failed: 1, unknown: 1}' "$out"
check "old-format files carry empty verdict and are not stale" 'all(.agents[]; .stale == false and .verdict == "")' "$out"
check "waiting sorts first" '.agents[0].spec == "delta"' "$out"
check "old finished run is dropped" '(.agents | map(.spec) | index("old")) == null' "$out"
check "old running run is kept" '(.agents | map(.spec) | index("stuck")) != null' "$out"
check "age is seconds since start" '(.agents[] | select(.spec == "alpha") | .age_s) == 3600' "$out"
check "fractional seconds and offsets parse" '(.agents[] | select(.spec == "beta") | .age_s) == 10800' "$out"
check "newest log is the log" '(.agents[] | select(.spec == "alpha") | .log) | endswith("alpha-1/primary.log")' "$out"
check "summary is the fallback log" '(.agents[] | select(.spec == "beta") | .log) | endswith("beta-1/summary.md")' "$out"
check "no log gives empty log" '(.agents[] | select(.spec == "gamma") | .log) == ""' "$out"
check "failure reason and harness carried" '(.agents[] | select(.spec == "gamma") | .reason) == "exit 1" and (.agents[] | select(.spec == "beta") | .harness) == "claude"' "$out"

out=$("$status" --max-age=500 "$runs")
check "--max-age widens the window" '(.agents | map(.spec) | index("old")) != null' "$out"

# Corrupt files are reported and skipped; the rest still prints.
mkdir -p "$runs/bad-json" "$runs/bad-type" "$runs/no-start" "$runs/no-state"
printf '{not json' >"$runs/bad-json/state.json"
printf '[1,2]\n' >"$runs/bad-type/state.json"
printf '{"spec":"x","state":"running"}\n' >"$runs/no-start/state.json"
: >"$runs/empty-file.txt"
out=$("$status" "$runs")
check "corrupt files become problems" '(.problems | length) == 3' "$out"
check "good runs survive corrupt neighbours" '(.agents | length) == 6' "$out"

# OMARCHY_TOWER_RUNS and multiple directories.
mkdir -p "$tmp/other"
out=$(OMARCHY_TOWER_RUNS="$tmp/other:$runs" "$status")
check "OMARCHY_TOWER_RUNS is honoured" '(.agents | length) == 6' "$out"

# bearcub's newer fields (waiting, pid, updated_at, log, verdict). now = 2026-12-11T12:00:00Z.
rm -rf "$runs"
mkdir -p "$tmp/logs"
printf 'x\n' >"$tmp/logs/live.log"
mkrun fresh-1 '{"spec":"fresh","state":"running","phase":"primary","started_at":"2026-12-11T11:00:00Z","pid":42,"updated_at":"2026-12-11T11:59:00Z","log":"'"$tmp"'/logs/live.log"}'
printf 'old\n' >"$runs/fresh-1/zzz-newer-guess.log"
mkrun wait-1 '{"spec":"wait","state":"waiting","phase":"primary","started_at":"2026-12-11T11:30:00Z","pid":42,"updated_at":"2026-12-11T11:59:50Z"}'
mkrun dead-1 '{"spec":"dead","state":"running","phase":"primary","started_at":"2026-12-11T10:00:00Z","pid":42,"updated_at":"2026-12-11T11:55:00Z"}'
mkrun deadwait-1 '{"spec":"deadwait","state":"waiting","phase":"primary","started_at":"2026-12-11T10:00:00Z","pid":42,"updated_at":"2026-12-11T11:00:00Z"}'
mkrun edge-1 '{"spec":"edge","state":"running","phase":"primary","started_at":"2026-12-11T10:00:00Z","updated_at":"2026-12-11T11:58:00Z"}'
mkrun ver-1 '{"spec":"ver","state":"done","phase":"done","started_at":"2026-12-11T09:00:00Z","updated_at":"2026-12-11T09:30:00Z","primary":{"harness":"claude"},"reviewer":{"harness":"hermes","verdict":"changes"},"verdict":"changes","log":"/does/not/exist.log"}'
printf 'sum\n' >"$runs/ver-1/summary.md"
mkrun ver-2 '{"spec":"ver2","state":"done","phase":"done","started_at":"2026-12-11T09:00:00Z","reviewer":{"harness":"hermes","verdict":"approve"}}'
mkrun finished-stale-1 '{"spec":"fin","state":"done","phase":"done","started_at":"2026-12-11T08:00:00Z","updated_at":"2026-12-11T08:10:00Z"}'
mkrun dead-old-1 '{"spec":"deadold","state":"running","started_at":"2026-12-01T08:00:00Z","updated_at":"2026-12-01T08:10:00Z"}'
out=$("$status" "$runs")
check "fresh heartbeat is working, not stale" '(.agents[] | select(.spec == "fresh")) | .state == "working" and .stale == false' "$out"
check "waiting stays waiting and sorts first" '(.agents[0].spec == "wait") and .agents[0].state == "waiting" and .agents[0].raw_state == "waiting"' "$out"
check "running with an old heartbeat is stale" '(.agents[] | select(.spec == "dead")) | .state == "stale" and .stale == true and .raw_state == "running"' "$out"
check "waiting with an old heartbeat is stale" '(.agents[] | select(.spec == "deadwait")) | .state == "stale" and .raw_state == "waiting"' "$out"
check "exactly 2 minutes old is not stale yet" '(.agents[] | select(.spec == "edge")) | .state == "working"' "$out"
check "finished runs are never stale" '(.agents[] | select(.spec == "fin")) | .state == "idle" and .stale == false' "$out"
check "stale is counted on its own, not as working" '.counts == {working: 2, idle: 3, waiting: 1, stale: 2, failed: 0, unknown: 0}' "$out"
check "stale sorts after working" '(.agents | map(.state)) == ["waiting", "working", "working", "stale", "stale", "idle", "idle", "idle"]' "$out"
check "an old stale run ages out like a finished one" '(.agents | map(.spec) | index("deadold")) == null' "$out"
check "state.json log wins over the newest log" '(.agents[] | select(.spec == "fresh") | .log) == "'"$tmp"'/logs/live.log"' "$out"
check "a log that does not exist falls back to summary.md" '(.agents[] | select(.spec == "ver") | .log) | endswith("ver-1/summary.md")' "$out"
check "top-level verdict is reported" '(.agents[] | select(.spec == "ver") | .verdict) == "changes"' "$out"
check "reviewer verdict is the fallback" '(.agents[] | select(.spec == "ver2") | .verdict) == "approve"' "$out"
check "no verdict is an empty string" '(.agents[] | select(.spec == "fresh") | .verdict) == ""' "$out"

# an unparsable heartbeat is not stale
mkrun badbeat-1 '{"spec":"badbeat","state":"running","started_at":"2026-12-11T11:00:00Z","updated_at":"yesterday-ish"}'
out=$("$status" "$runs")
check "an unparsable updated_at is never stale" '(.agents[] | select(.spec == "badbeat")) | .state == "working" and .stale == false' "$out"
