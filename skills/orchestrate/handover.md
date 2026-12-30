# Hand over

At a break between hand-offs, or while builders work, suggest a fresh
orchestrator session when context reaches about 100k tokens. Rewrite
`.orchestration/now.md` each time, keeping it under 40 lines. Use the main
checkout's `.orchestration/` even from another worktree. Link to IDs and log
entries for details. The run log keeps the history.

Keep standing project and machine how-tos you learn in
`.orchestration/guide.md`. Delegations and other rules the person sets
belong in `docs/orchestration.md`, changed only through their merge.

Read the orchestration doc and guide at pick-up, then `now.md` and live
state. For fid, use the helper below. Give the person this line to paste
in the new session, from the project's checkout:

> You're this project's new orchestrator. Read `.agents/skills/orchestrate/SKILL.md` and do its Pick up steps. The old session is closed.

## Template for `.orchestration/now.md`

```markdown
# Now (<YYYY-MM-DD HH:MM, timezone>)

## Next step
<The first action the fresh session takes, with its dependencies.>

## Work in flight
<Each task/PR, worktree or session, what it waits on, and what to check next.>

## Order of work
<What comes next, what can run together and which merges must go first.>

## Owed
<Unfinished promises, who needs them, and when.>

## Open ideas
<Unsettled ideas and the person's latest view on each.>
```

## With fid

Run `python3 <scripts>/fid-orch.py state` anywhere in a checkout or its
worktrees. It reads the ledger, GitHub and machine, and wins over `now.md`.
Start `python3 <scripts>/fid-orch.py watch [hours]` in the background (14
hours by default). Restart it after each report. It keeps its place in
`.orchestration/watch.json`. Keep that file between sessions. `state` also
shows the last watch report in case the old session missed it. It waits for
loops to end and their PR checks to settle, approved merges and their push
CI, decisions needing attention, and low memory or disk. For the actual
fast-forward or restart after a merge, use `after-merge.sh` as step 5 says.

`ready <pr>` checks live readiness, prints criteria and the description,
and names any affected plan approval. With `--reason 'facts'` it saves the
person's gated line in `.orchestration/line-<pr>.txt`. Add `--epic-reason`
if a plan approval would lapse. The line runs the helper's read-only
`check` after approval, using the same readiness checks and the report's
original PR, hand-off, worktree and affected plan approvals. It checks the
judge from the same fid response. The line cannot guard against changes
between its last read and the merge. Read it with
catch-up's [gated-line.md](../catch-up/gated-line.md). It is for the person to run.

Optional settings in `.orchestration/orch.json`

```json
{
  "person": "mark",
  "ignore": [],
  "judge": true,
  "memory_mib": 1500,
  "disk_free_mib": {"/tmp": 800}
}
```

These are the defaults. `ignore` lists parked task or epic IDs. If the
project has no merge judge, set `judge` to false; a recorded current judge
round still requires its revealed call in the gated line. Set the disk
paths and minimum free MiB for this machine, relative to the project's main
checkout or absolute. The helper needs Python 3.9+, Linux `/proc`, git,
`gh` and fid. It never fetches or runs a person's command. For short test
watches, `ORCH_POLL` sets seconds between readings (15 by default),
`ORCH_WAIT` limits the number of readings, and `ORCH_APPROVAL_WAIT` and
`ORCH_ALLOWANCE_WAIT` set the seconds before reporting an unresolved approval
or unused rework allowance (300 and 150 by default).
