# Rules for every run

- Work only on your own branch/worktree. Do not push, do not merge, do not touch other branches or other repos unless the spec names them.
- Read AGENTS.md and the nearest docs first. Smallest correct change; keep existing conventions (every `bin/omarchy-*` script: `#!/bin/bash` plus an `# omarchy:summary=` line; migrations are `migrations/<unix-ts>.sh`; change only human-visible text when renaming).
- Never put secrets or credentials anywhere. Never read other tools' credentials.
- Run the spec's acceptance checks and report REAL output. If a check cannot run here, say so; do not claim it passed.
- Finish by writing `specs/<name>/RESULT.md`: what changed, commands run with real results, what is unverified, open questions. Commit everything on your branch.
