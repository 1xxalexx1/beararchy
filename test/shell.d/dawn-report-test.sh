#!/bin/bash

set -euo pipefail

source "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/base-test.sh"

jq -e '.id == "omarchy.dawn-report" and (.kinds | index("overlay")) and .entryPoints.overlay == "DawnReport.qml"' "$ROOT/shell/plugins/dawn-report/manifest.json" >/dev/null || fail "dawn report manifest declares an overlay"
[[ -f $ROOT/shell/plugins/dawn-report/DawnReport.qml ]] || fail "dawn report entry point exists"
for key in title nothing finished failed running waits; do
  jq -e --arg k "dawnReport.$key" 'has($k)' "$ROOT/default/i18n/en/shell.json" >/dev/null || fail "English catalog has dawnReport.$key"
done
jq -e '[.bar.layout[][] | .id] | index("omarchy.tower-hud") != null' "$ROOT/config/omarchy/shell.json" >/dev/null || fail "tower HUD is on the default bar"
pass "dawn report plugin and tower HUD are wired in"

run_node_test <<'JS'
const fs = require('fs')
const source = fs.readFileSync(root + '/shell/plugins/dawn-report/Model.js', 'utf8').replace('.pragma library', '')
const M = new Function(source + '\nreturn {parseReport, rows}')()

assertDeepEqual(M.parseReport('').finished, [], 'empty output is an empty report')
assertDeepEqual(M.parseReport('{oops').waits, [], 'corrupt output is an empty report')
assertEqual(M.parseReport('[1]').ran, 0, 'wrong shape is an empty report')
const r = M.parseReport('{"ran":3,"finished":[{"spec":"a","by":"claude","review":"review: ok"},null,"x"],"failed":[{"spec":"b","reason":"primary: boom"}],"running":[{"spec":"c"}],"waits":["merge a","",5]}')
assertEqual(r.ran, 3, 'ran is kept')
assertEqual(r.finished.length, 1, 'non-object finished entries are dropped')
assertDeepEqual(r.waits, ['merge a'], 'only non-empty string waits are kept')
const rows = M.rows(r)
assertDeepEqual(rows.filter((x) => x.kind === 'heading').map((x) => x.key),
  ['finished', 'failed', 'running', 'waits'], 'one heading per non-empty section')
assertEqual(rows[1].text, 'a  by claude  —  review: ok', 'finished line')
assertEqual(rows[3].text, 'b  —  primary: boom', 'failed line')
assertEqual(M.rows(M.parseReport('')).length, 0, 'an empty report has no rows')
JS
pass "dawn report model parses and lays out the report"

run_node_test <<'JS'
const fs = require('fs')
const source = fs.readFileSync(root + '/shell/plugins/dawn-report/Model.js', 'utf8').replace('.pragma library', '')
const M = new Function(source + '\nreturn {parseReport, rows}')()

const r = M.parseReport('{"ran":2,"finished":[],"failed":[],"running":[{"spec":"w","waiting":true}],"stale":[{"spec":"d"},7],"waits":[]}')
assertEqual(r.stale.length, 1, 'stale entries are parsed, non-objects dropped')
assertEqual(M.parseReport('{"ran":0}').stale.length, 0, 'a report from an older night-shift has no stale list')
const rows = M.rows(r)
assertDeepEqual(rows.filter((x) => x.kind === 'heading').map((x) => x.key), ['running', 'stale'], 'stale gets its own section')
assertEqual(rows[1].text, 'w  —  waiting for input', 'waiting runs say so')
assertEqual(rows[3].text, 'd  —  no heartbeat, conductor gone', 'stale line')
JS
pass "dawn report shows stale and waiting runs"
