#!/bin/bash

set -euo pipefail

source "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/base-test.sh"

run_node_test <<'JS'
const fs = require('fs')
const source = fs.readFileSync(root + '/shell/plugins/tower-hud/Model.js', 'utf8').replace('.pragma library', '')
const M = new Function(source + '\nreturn {parseStatus, ageLabel, tooltipText, clickTarget, shellQuote, openLogCommand, windowStates, maxWindows}')()

assertDeepEqual(M.parseStatus('').agents, [], 'empty output is an empty tower')
assertDeepEqual(M.parseStatus('{oops').agents, [], 'corrupt output is an empty tower')
assertDeepEqual(M.parseStatus('{"agents":"x"}').agents, [], 'wrong shape is an empty tower')
const parsed = M.parseStatus('{"agents":[{"spec":"a","state":"working","age_s":90,"log":"/x/a.log"},null],"problems":[{}]}')
assertEqual(parsed.agents.length, 1, 'non-object agents are dropped')
assertEqual(parsed.problems, 1, 'problems are counted')

assertEqual(M.ageLabel(5), '5s', 'seconds')
assertEqual(M.ageLabel(90), '1m', 'minutes')
assertEqual(M.ageLabel(7200), '2h', 'hours')
assertEqual(M.ageLabel(200000), '2d', 'days')
assertEqual(M.ageLabel('junk'), '0s', 'junk age')

assertEqual(M.tooltipText([]), 'Tower: no agents', 'empty tooltip')
assertEqual(M.tooltipText([{state: 'failed', spec: 'g', age_s: 60, reason: 'exit 1'}, {state: 'working', id: 'r', age_s: 3}]),
  'failed  g  1m  (exit 1)\nworking  r  3s', 'tooltip lists every agent')

assertEqual(M.tooltipText([{state: 'stale', spec: 's', age_s: 600}]), 'stale  s  10m  (stale: no heartbeat)', 'stale runs say so')
assertEqual(M.tooltipText([{state: 'idle', spec: 'v', age_s: 60, verdict: 'changes'}, {state: 'idle', spec: 'w', age_s: 60, verdict: ''}]),
  'idle  v  1m  [changes]\nidle  w  1m', 'the verdict is in the tooltip, an empty one is not')
assertEqual(M.openLogCommand(M.clickTarget([{spec: 's', state: 'stale', log: '/r/live.log'}])),
  "omarchy-launch-tui --title='tower: s' less +F '/r/live.log'", 'click opens the log named by state.json')

assertEqual(M.clickTarget([{spec: 'a', log: ''}, {spec: 'b', log: '/l'}]).spec, 'b', 'click skips runs without a log')
assertEqual(M.clickTarget([{spec: 'a'}]), null, 'no log, no target')
assertEqual(M.openLogCommand(null), '', 'no target, no command')
assertEqual(M.shellQuote("it's"), "'it'\\''s'", 'single quotes are escaped')
assertEqual(M.openLogCommand({spec: 'a b', log: "/p/it's.log"}),
  "omarchy-launch-tui --title='tower: a b' less +F '/p/it'\\''s.log'", 'log command is quoted')
assertEqual(M.windowStates(Array.from({length: 12}, () => ({state: 'idle'}))).length, M.maxWindows, 'glyph caps its windows')
JS
