# bearcub-gaps: result

Branch `bearcub-gaps` (worktree `/home/alex/.claude/worktrees/bearcub-gaps`). Nothing pushed, merged or tagged.

## What changed

All five items, in `internal/conductor/` plus `cmd/bearcub/main.go`:

1. `waiting` state: `state` can now be `running|waiting|done|failed`. While a child runs, a heartbeat goroutine (`heartbeat.go`) checks its log; if the log has been silent 15 s and the last four lines look like an approval or input prompt (`looksBlocked` in `verdict.go`), state becomes `waiting`, back to `running` when output resumes. This is a heuristic over output; bearcub still cannot see a prompt that never reaches the log.
2. `pid` and `updated_at` in `state.json`, refreshed every 20 s and at each step/phase change. state.json is now written when the run starts (before, it was only written at the end, so a running run was invisible). Staleness rule: running/waiting with `updated_at` older than 2 minutes (`conductor.StaleAfter`, `IsStale`) is dead. `status` prints `stale`; stale runs do not count against `max_parallel`. A file with no `updated_at` is never called stale. The file is not rewritten for a dead run; readers apply the rule.
3. `log`: absolute path of the log of the step running now (last primary/reviewer step after the run).
4. Both review prompts ask for a final `VERDICT: approve|changes|reject` line. `ParseVerdict` reads the last non-empty line of `review.md`; stored as `verdict` and `reviewer.verdict`, panel opinions as `panel[].verdict`. Shown in `status`.
5. `bearcub queue add|list|rm <spec>` and `queue run`; `.bearcub/queue.json` (`queue.go`). Runs pending specs in order via the same runner as `conductor run`; success removes the item, failure keeps it marked `failed` with the reason and the queue goes on; exit 1 if any failed.

New fields are all optional and omitted when empty (tested against an old-format file). Docs: `docs/features/conductor.md` (new "state.json" and "Queue" sections), `docs/architecture.md`, `docs/README.md`, `README.md`, `bearcub --help` text.

## Commands run (real results)

- `gofmt -l .`: no output.
- `go build ./...`: ok. `go vet ./...`: ok. `GOOS=windows go vet ./...`: ok.
- `go test ./...`: every package `ok` (cmd/bearcub, acp, conductor, pty, ui, and the rest; no failures).
- `go test -race -count=1 ./internal/conductor/`: ok.
- Flaky `internal/pty` `TestSessionCoalescedOutputKeepsOrder`, run 3 times alone with `-count=1`: passed 3 of 3 (also passed in the full run). Not seen failing.
- New tests: heartbeat/waiting with a blocking fake starter, state written mid-run, staleness (`IsStale`, `ListRunsAt`, max_parallel), old state file, `ParseVerdict`, verdict stored end to end, queue add/list/rm, queue run with fake agents on PATH (order, a failing spec kept, skipped on rerun).

## Unverified

- No real agent was run. `waiting` detection is tested only with a fake child printing `(y/n)`; whether real Claude/Codex/Vibe prompts match the marker list is unknown.
- `scripts/smoke.sh` and the TUI were not run (no UI change).
- The tower-hud script (`bin/omarchy-tower-status` in the other repo) and night shift were not touched: they do not yet read `pid`/`updated_at`/`log`/`verdict` or use `bearcub queue`.

## Open questions

- `log` points at the current step's log rather than strictly the primary log, since the HUD wants what is live. Say if it should always be the primary log.
- A failed queue item stays and is skipped rather than retried; a retry would hit the existing branch anyway.
