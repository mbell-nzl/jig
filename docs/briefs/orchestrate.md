# Brief: `orchestrate`, running a project through fresh builders (slice 4)

Written by a fresh Claude Opus 5.5 session, after `catch-up` has merged;
reviewed by GPT-6.3 Astra and a separate fresh Opus 5.5 session with
`review-skill`. Follow `AGENTS.md`. Sources are under
`/home/mark/projects/external` (written `external/`), and the
orchestrator's notes under
`/home/mark/.claude/projects/-home-mark-projects-fid/` (written `notes/`).
Invocation: by name, at the start of an orchestration session.

## Job

How one orchestrator session runs a project for Mark: it plans and writes
briefs, starts a fresh builder session per task, gets each change
reviewed, merges only what Mark has delegated, answers only what he has
delegated, reports with `catch-up`, and picks up cleanly after the session
ends. It is generic; a "With fid" section covers fid and its loop. It is
written from the fid reset's own orchestration, which ran about 90 tasks.

## Read first

- fid's `docs/reset/2026-12-13-jig-skills-review.md`: decision 6 and
  revision 1.
- Every file in `notes/memory/`: the standing rules this practice built,
  each with its reason.
- `notes/orchestration/decisions-so-far.md`: read entries O560 to the end
  for how a day of orchestration runs, and search earlier entries when a
  rule's reason is unclear.
- The scripts in `notes/orchestration/`: `loop-run.sh`,
  `await-merge-and-continue.sh`, `start-on-approval.sh`, `repin.sh`,
  `file-pretrial-epics.sh`.
- `external/mattpocock-skills/skills/in-progress/chief-of-staff/SKILL.md`,
  `.../software-factory/SKILL.md`,
  `external/cursor-plugins/pstack/skills/show-me-your-work/SKILL.md` and
  `external/superpowers/skills/subagent-driven-development/SKILL.md`.
- fid's `loops/README.md`.

## Decided (decision 6, C, and its minor items)

1. **Where the orchestrator's state lives:**
   - standing rules (each delegation with its date and scope, and the
     reporting rules) in one orchestration doc in the project repo, changed
     only with the person's approval; the skill says how to start one;
   - scripts in this skill's folder, with fid steps behind a flag;
   - the run log and watcher output in a gitignored project folder
     (`.orchestration/`), its entries numbered and dated and pointing at IDs
     rather than repeating records.
2. **Core rules:** the orchestrator plans, writes briefs, routes work and
   reports, and never writes product code; each task gets one fresh builder
   session; review uses another model when one is available; the person
   approves epics and high-risk merges.
3. **Merge discipline:** CI green on the reviewed head, the merge pinned to
   that head, open PRs rehearsed together with the cheapest absorbing
   conflicts, and approve and merge handed over as one gated line.
4. **Resume:** watchers die with the session, so reconcile before acting:
   check what merged, which tasks are done, and restart any watcher still
   needed.
5. **Reports** use `catch-up`.
6. **Delegation:** merges and answers the person has delegated carry a
   stated prefix naming the delegation; approvals, waivers, lane changes
   and check changes are never delegated. Subagents only when the person
   asks for them.
7. **Watch for:** usage limits that stop a session mid-task, an agent that
   waits on its input, and changes that touch the loop itself (which need a
   manual restart).

## With fid

The loop (`loop-run.sh`, one worktree and `LOOP_EPIC` per loop), the
watchers that wait for a merge, check approval came first, wait for CI and
restart the loop, re-pinning the installed fid on a ledger copy first,
reading the ledger (`fid sql`), delegated answers to parked questions, and
the commands the person runs to approve and close epics. Generalise the
scripts: no hard-coded repository, paths or task IDs.

## Leave out

Anything that only applies to fid's own repo (Go suite timings, fid's
re-pin specifics beyond the general step), personal details, and the run
log's history itself.

## Done when

`SKILL.md`, the generalised scripts (each with a usage line) and
`SOURCES.md` exist; the PR shows the orchestration doc the skill would
start for a new project, and maps each memory file to where its rule now
lives (skill, orchestration doc, `catch-up`, or dropped with a reason).
