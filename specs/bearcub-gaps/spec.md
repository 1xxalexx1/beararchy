# bearcub: the gaps found while building the HUD and night shift
Repo: ~/coding/bearcub (Go, see its AGENTS.md; hard rules there still apply: only unmodified vendor CLIs are spawned, no credentials read, no model HTTP APIs). Read ~/coding/beararchy/beararchy/specs/tower-hud/RESULT.md and specs/night-shift/RESULT.md first. Implement the smallest changes, each with tests:
1. A `waiting` run state (blocked on approval/human input) written to `state.json`, so the HUD can light red from real data.
2. A `pid` and a heartbeat timestamp (`updated_at`, refreshed while running) in `state.json`, so a crashed conductor can be detected as stale instead of `running` forever. Document the staleness rule (heartbeat older than 2 minutes).
3. An optional `log` field in `state.json` pointing at the primary log.
4. The reviewer prompt asks for a final line `VERDICT: approve|changes|reject`, and the parsed verdict is stored in the run state.
5. A queue: `bearcub queue add|list|rm <spec>` and `bearcub queue run` processing the queue in order, state in `.bearcub/queue.json`, so night shift can drive it (night shift currently keeps a plain file in ~/.local/state/omarchy/night-shift/).
Keep state.json backward compatible (new fields optional). Acceptance: `go build ./... && go vet ./... && go test ./...` all real output (the flaky `internal/pty` test `TestSessionCoalescedOutputKeepsOrder` may fail: run it 3 times and report, do not hide it). Update docs and the README. Do not tag or push a release.
