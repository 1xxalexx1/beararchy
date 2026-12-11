.pragma library

// Pure helpers for the dawn report panel, kept out of the QML so node can test
// them. The input is the output of `omarchy-night-shift report --json`.

function emptyReport() {
  return { ran: 0, finished: [], failed: [], running: [], stale: [], waits: [] }
}

function objects(value) {
  return Array.isArray(value) ? value.filter(function(v) { return v && typeof v === "object" }) : []
}

// Anything that is not the expected shape is an empty report, never an exception.
function parseReport(text) {
  var parsed
  try {
    parsed = JSON.parse(String(text || ""))
  } catch (e) {
    return emptyReport()
  }
  if (!parsed || typeof parsed !== "object") return emptyReport()
  return {
    ran: Number(parsed.ran) || 0,
    finished: objects(parsed.finished),
    failed: objects(parsed.failed),
    running: objects(parsed.running),
    stale: objects(parsed.stale),
    waits: Array.isArray(parsed.waits) ? parsed.waits.filter(function(w) { return typeof w === "string" && w !== "" }) : []
  }
}

// Flat rows for the panel: a heading row per non-empty section, then its items.
// Headings carry a section name; the QML translates it.
function rows(report) {
  var out = []
  function section(key, items, line) {
    if (items.length === 0) return
    out.push({ kind: "heading", key: key, count: items.length, text: "" })
    items.forEach(function(item) { out.push({ kind: "item", key: key, count: 0, text: line(item) }) })
  }
  section("finished", report.finished, function(r) {
    return (r.spec || r.run || "?") + "  by " + (r.by || "?") + "  —  " + (r.review || "")
  })
  section("failed", report.failed, function(r) {
    return (r.spec || r.run || "?") + "  —  " + (r.reason || "")
  })
  section("running", report.running, function(r) { return (r.spec || r.run || "?") + (r.waiting ? "  —  waiting for input" : "") })
  section("stale", report.stale, function(r) { return (r.spec || r.run || "?") + "  —  no heartbeat, conductor gone" })
  section("waits", report.waits, function(w) { return w })
  return out
}
