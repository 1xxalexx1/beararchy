#!/bin/bash

set -euo pipefail

source "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/base-test.sh"

# Every omarchy-* command the menu runs (in an action, a when, a checked or a
# disabled condition) must be a script in bin/, and every shell plugin it
# summons must have a manifest.
run_node_test <<'JS'
const fs = require('fs')
const menu = requireFromRoot('shell/plugins/menu/MenuModel.js')
const items = menu.parseMenuJsonc(fs.readFileSync(path.join(root, 'default/omarchy/omarchy-menu.jsonc'), 'utf8'))
assert(items.length > 50, 'the menu definition parses')

const bins = new Set(fs.readdirSync(path.join(root, 'bin')))

function walk(dir, out) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name)
    if (entry.isDirectory()) walk(full, out)
    else if (entry.name === 'manifest.json' || entry.name.endsWith('.manifest.json')) out.push(full)
  }
  return out
}
const pluginIds = new Set(walk(path.join(root, 'shell/plugins'), []).map((f) => JSON.parse(fs.readFileSync(f, 'utf8')).id))

const missing = []
const missingPlugins = []
for (const item of items) {
  for (const field of ['action', 'when', 'checked', 'disabled']) {
    const text = item[field]
    if (typeof text !== 'string') continue
    // Package names (omarchy-pkg-present omarchy-emacs) and grep patterns are not commands.
    const scrubbed = text.replace(/omarchy-pkg-(?:present|add|drop)\s+\S+/g, '').replace(/grep\s+-\S*\s+'[^']*'/g, '')
    for (const m of scrubbed.matchAll(/(?:^|[\s;&|({"'`=])(omarchy-[a-z0-9][a-z0-9-]*)(?=$|[\s;&|)}"'`])/g)) {
      if (!bins.has(m[1])) missing.push(`${item.id}.${field}: ${m[1]}`)
    }
    for (const m of text.matchAll(/omarchy-shell\s+shell\s+(?:summon|toggle|show)\s+(omarchy\.[a-z0-9.-]+)/g)) {
      if (!pluginIds.has(m[1])) missingPlugins.push(`${item.id}.${field}: ${m[1]}`)
    }
  }
}
assert(missing.length === 0, 'menu entries reference only commands that exist in bin/', JSON.stringify(missing))
assert(missingPlugins.length === 0, 'menu entries summon only shell plugins that exist', JSON.stringify(missingPlugins))

// The wired-in features are reachable.
const byId = Object.fromEntries(items.map((i) => [i.id, i]))
for (const [id, needle] of [
  ['ask-the-tower', 'omarchy-ask-the-tower'],
  ['system.night-shift.on', 'omarchy-night-shift on'],
  ['system.night-shift.off', 'omarchy-night-shift off'],
  ['system.night-shift.report', 'omarchy.dawn-report'],
  ['setup.security.remote-agent-setup', 'omarchy-setup-remote-agent'],
  ['setup.security.remote-agent-remove', 'omarchy-remote-agent-remove'],
]) {
  assert(byId[id] && byId[id].action.includes(needle), `menu entry ${id} runs ${needle}`)
}
JS

pass "menu references only existing commands and plugins"
