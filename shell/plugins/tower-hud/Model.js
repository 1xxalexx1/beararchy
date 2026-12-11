.pragma library

// Pure helpers for the tower HUD, kept out of the QML so node can test them.

// Most windows the glyph draws; the tooltip still lists every agent.
var maxWindows = 9

// Parses omarchy-tower-status output. Anything that is not the expected
// shape is an empty tower, never an exception.
function parseStatus(text) {
  var parsed
  try {
    parsed = JSON.parse(String(text || ""))
  } catch (e) {
    return { agents: [], problems: 0 }
  }
  if (!parsed || !Array.isArray(parsed.agents)) return { agents: [], problems: 0 }
  return {
    agents: parsed.agents.filter(function(a) { return a && typeof a === "object" }),
    problems: Array.isArray(parsed.problems) ? parsed.problems.length : 0
  }
}

function ageLabel(seconds) {
  var s = Math.max(0, Math.floor(Number(seconds) || 0))
  if (s < 60) return s + "s"
  if (s < 3600) return Math.floor(s / 60) + "m"
  if (s < 86400) return Math.floor(s / 3600) + "h"
  return Math.floor(s / 86400) + "d"
}

// One line per agent, for the hover tooltip.
function tooltipText(agents) {
  if (!agents.length) return "Tower: no agents"
  return agents.map(function(a) {
    var line = a.state + "  " + (a.spec || a.id) + "  " + ageLabel(a.age_s)
    if (a.state === "failed" && a.reason) line += "  (" + a.reason + ")"
    if (a.state === "stale") line += "  (stale: no heartbeat)"
    if (a.verdict) line += "  [" + a.verdict + "]"
    return line
  }).join("\n")
}

// The run the click opens: the first agent that needs attention, else the
// first one with a log (state.json's own `log` when bearcub wrote one). The status script already sorts waiting first.
function clickTarget(agents) {
  for (var i = 0; i < agents.length; i++)
    if (agents[i].log) return agents[i]
  return null
}

// Single-quote a value for the shell command string the bar runs.
function shellQuote(value) {
  return "'" + String(value).replace(/'/g, "'\\''") + "'"
}

function openLogCommand(agent) {
  if (!agent || !agent.log) return ""
  var title = "tower: " + (agent.spec || agent.id)
  return "omarchy-launch-tui --title=" + shellQuote(title) + " less +F " + shellQuote(agent.log)
}

// Window states the glyph paints, in order: at most maxWindows.
function windowStates(agents) {
  return agents.slice(0, maxWindows).map(function(a) { return a.state })
}
