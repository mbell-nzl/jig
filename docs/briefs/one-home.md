# Brief: one-home (plan-work: a brief doesn't repeat the tracker)

`plan-work` tells planners to put each task's criteria, risk level, blockers and
the epic's validations in the epic brief. Where a project keeps those in a
tracker, everything is written twice, the copies drift, and finished briefs pile
up. In fid, 40 of 57 briefs describe finished work. Mark agreed on 2026-12-26 that
each kind of information gets one home. This is a small change to one skill:
GPT-6.3 Astra reviews it.

## Read first

`AGENTS.md` ("Writing a kit skill"), `skills/plan-work/` (all three files), and how
`build`, `orchestrate`, `catch-up` and the `review-*` skills use briefs.

## What to change

- **One home.** When the project tracks its work in a tracker, the tracker holds each
  task's outcome, criteria, risk level or lane, order, blockers and status, and the
  epic's validations. The epic brief then holds only what the tracker can't: the goal
  and why, the design and the choices behind it, limits that several tasks share, and
  what is out of scope. It names each slice by ID and title. It doesn't repeat the
  rest.
- **No tracker, no change.** A project without one still gets today's full brief,
  because the brief is then the only home. Keep `briefs.md` as one template that shows
  which sections to leave out when a tracker holds them, not two copies of it.
- **A task brief** stays the exception, for a design choice, risky work or interacting
  rules the criteria can't carry. It doesn't copy the criteria from the tracker.
- **An epic whose tasks say everything needs no brief.** Today the skill asks for one
  for every epic. With a tracker, allow none, and have the hand-over say so.
- **End of life.** A brief goes when the thing it's named after is finished: a task's
  when the task is done, an epic's when the epic closes. Anything lasting moves to the
  project's specs or decisions first. It's deleted in a later docs change, never in the
  pull request that does the work, because reviewers read it there. git keeps the old
  version. Say this once, in the shortest form that works.
- **With fid.** That section says the fid issue is the tracker and which commands hold
  what. `--spec-md` is set only when there is a brief.
- Step 3's check of the plan covers criteria and validations wherever they live.

A project's own rules win where they differ, as they do now. Change another skill only
if a sentence in it would contradict this, and list each in the PR. Update
`skills/plan-work/SOURCES.md`. Don't change the skill's triggers or its hand-over gates.

## Done when

- The plan-work skill reads correctly with its "With fid" section deleted.
- Following it with a tracker gives no brief, or one with no criteria, risk levels,
  blockers or validations in it. Following it without one gives the same brief as before.
- No other skill still says the brief holds criteria when a tracker does.
- `SKILL.md` stays readable in about a minute; the change adds as few lines as it can.
