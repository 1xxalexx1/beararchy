# Syncing upstream Omarchy

Beararchy was forked from `omacom/omarchy`, branch `quattro`, at commit `45d2137`, and the fork's history was then squashed. There is **no shared git history** with upstream: `git merge upstream/quattro` would try to merge unrelated histories and produce a mess. Upstream changes are brought in by hand.

## The routine

1. Fetch and review what changed, without touching your branch:

   ```bash
   bin/beararchy-upstream-sync
   ```

   This fetches `upstream quattro`, lists the commits since the commit recorded in `.upstream-sync-commit` (initial value: `45d2137`), shows a diff stat, and re-runs the removal checks from `AGENTS.md` section 6 against the upstream tree, printing anything removed that has come back. It never modifies the current branch; the scratch worktree it creates is removed when the script exits. Exit status 1 means upstream re-added removed things.

2. Cherry-pick the upstream commits you want, one at a time, from a clean tree:

   ```bash
   git fetch upstream quattro
   git cherry-pick <commit>
   ```

   Resolve conflicts like this and nothing else (from `AGENTS.md` section 6):

   - `AGENTS.md`: keep OURS always (upstream's version lives in `agents/UPSTREAM-AGENTS.md`; take their changes into that file).
   - Any file this fork deleted (web-app launchers, web-app bindings, preinstalled apps, Chrome offers): keep it deleted (`git rm`).
   - Package lists: re-check `install/` for removed names afterwards (the script does this for you against upstream's tip).
   - Read every new file in `migrations/` before committing. They run on real machines.
   - Anything else: stop and ask the maintainer.

   After a squash there is no merge base, so a plain `git cherry-pick` of a normal upstream commit works, but conflicts will be verbose. For wide-ranging commits it is often easier to read the diff (`git diff <synced-commit>..upstream/quattro -- <path>`) and apply the parts you want by hand.

3. Re-run the verification greps from `AGENTS.md` sections 1, 2 and 6.

4. When everything is merged, record it:

   ```bash
   bin/beararchy-upstream-sync --mark-synced
   ```

   This writes the fetched upstream commit into `.upstream-sync-commit` (a one-line file at the repo root, committed to the repo). Only run it after the upstream changes are actually in `main`; the next `beararchy-upstream-sync` run diffs from that point.

## Notes

- The `upstream` remote is read-only. Never push to it.
- Add the remote once, if it is missing: `git remote add upstream https://github.com/omacom/omarchy.git`
- Never take an upstream change that rebrands anything, or that adds back the removed apps, launchers, or Chrome defaults. The removal checks in step 1 exist to catch exactly that.
