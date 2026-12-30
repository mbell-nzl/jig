---
name: catch-up
description: Catch the person up in one message - what waits on them, what happened, each call with your pick, and the commands to run. Use for "catch me up", "where are we?" or any report back, and when a skill or prompt says to report with catch-up. Not for a design interview (grill) or re-pitching one message plainly (own-words).
disable-model-invocation: true
---

# Catch up

Write one message the person can act on without scrolling back. Assume they
remember their own last message and nothing after it.

## 1. Gather

Gather by reading, and leave new work until after the report. Collect what
happened since the person's last message: your work, other sessions'
reports, and reviews. Check the current state of each PR, check run and
review you'll mention, and each number against its source.

List what waits on the person: each call or step only they can take, such
as an approval, a merge, a design choice or access you lack, including any
still waiting from before their last message. Work you can still do
yourself, and calls the work doesn't need, stay off it.

Settle minor calls yourself: names, statuses, wording that restates a
decision the person made, and whatever the project's rules already decide.
Product behaviour, architecture, the data model, public interfaces, review
policy, anything that lowers a check or a bar, and anything the project's
`AGENTS.md` says to ask about go on the list. So do approvals, merges,
waivers and check changes, always.

Done when each item on the list has its link, what it changes, your pick,
the evidence for the pick, its risk, and any reviewer or judge who disagrees
with the pick. Write "unknown" for a fact you don't have.

## 2. Write

Use plain words and short sentences, like one person catching up another.
Say what changed for the person, not how you did it. Name each PR, task and
session by its number and a name the person knows. Leave out hashes, paths
and counts unless the person needs one to act.

In this order:

1. **One line** naming what waits on the person, or saying nothing does. If
   nothing happened either, say so and stop.
2. **What happened,** in under 100 words. One line per thing the person
   asked for: what came of it, and whether it's done, still running, failed
   or not checked. Work that waits on the person isn't done. Leave out
   what a call below says. Then "Settled unless you object:" with one line
   per minor call you settled. Then one line on what you'll do next.
3. **Each call,** riskiest first, in about 60 words before its commands.
   First, any reviewer or judge who disagrees with your pick. Then the call;
   your pick, with anything that must happen first or can't be undone; what
   it changes for behaviour, policy and usage; the evidence; and the risk,
   even when it's low. For a call between options, give each option with
   what it gets and what it costs. When several items share a call, give
   the call and pick once, then one line per item.
4. **A design call,** if one waits, last. Read
   [design-call.md](design-call.md) before writing it.

Give every item in full, however long the message gets.

Finding hidden technical defects is the reviewers' job, not the person's:
say whether every review finding is fixed, and name only those still open,
answered rather than fixed, or that changed behaviour.

Every status line about an open PR the person merges ends with "not ready:
<what's left>" or "Ready for you to merge: #N". Write the second only when
nothing but the person's own steps is left.

### Commands

Give each command the person runs complete, in its own code block under its
call. It must run where they'll paste it: say the directory, or name the
repository. Quote text so the shell passes it unchanged. Pin a merge to the
commit that was reviewed where the host allows it (on GitHub,
`gh pr merge <n> --match-head-commit <sha>`, with the project's merge
method). The fid helper uses a merge commit (`--merge`). If the project
squashes or rebases, write its line from [gated-line.md](gated-line.md).

When an approval and a merge go together, give them as one gated line. It
merges only if the approval printed its whole documented success line and,
where the project uses a merge judge, only if the judge's revealed verdict
on the version your report names says merge. Read
[gated-line.md](gated-line.md) before writing a report with such a line, and
before your next message whenever the line stopped.

Reason text the person will sign, such as an approval's reason, states facts
only: what was reviewed, what passed, on which commit. Ask about any doubt
of your own on a separate line, outside the reason.

## 3. Check, then send

Send when each of these holds:

- Every claim is something you observed. A failure is reported as a
  failure; anything not run says "not checked".
- Dates are YYYY-MM-DD.
- Every command runs as pasted, with nothing left to fill in.
- Every open PR the person merges has its "not ready" or "Ready for you to
  merge" line.
- The message reads alone: nothing sends the person back to an earlier one.

## With fid

- Start the list of what waits from `fid status`: its NEEDS YOU block.
- Name tasks, review rounds, hand-offs, questions and decisions by their fid
  IDs. For each task you bring for approval, name the hand-off your report
  describes: `.result.handoff.id` from `fid show <task> --json`.
- Read the merge judge from the same JSON: the last of `.result.judge_rounds`
  whose `handoff_id` is that hand-off or whose `current` is true.
  If that round has `"sealed": true`, say it's sealed and
  that the gated line checks it. If it's revealed, report it as you would a
  reviewer. Read the judge setting as described in orchestrate's
  [handover.md](../orchestrate/handover.md). If a judge is due and there's no
  round, the task waits for one. A judge-free project needs a judge check
  only when a current round was recorded. Read the round the same way after
  the line runs.
- Give the person's fid commands with their actor and a facts-only reason.
  `fid approve` prints only `✓ Approved <task> · decision <id>` to standard
  output, where `<id>` is `PDN-` and six hex digits. It approves the task's
  latest hand-off, which its prompt shows as
  `Hand-off <hand-off> · <base>..<head>` before `Type <task> to approve:`.
  For merge commits, use orchestrate's `scripts/fid-orch.py ready <pr>
  --reason '<facts>'` as described in handover.md. It checks the current
  hand-off and readiness after the approval, with a judge check when due.

  Just before the line, tell the person to type the task ID at the prompt
  only if it shows the hand-off you named, and otherwise to press Enter,
  which cancels, and ask for a fresh report.

  The others:

  ```sh
  fid epic approve <epic> --actor human:<name> --reason '<facts>'
  fid done <epic> --actor human:<name> --reason '<facts>'
  fid accept <id> --actor human:<name> --reason '<facts>'
  ```

- When the person settles a design call that answers a parked question,
  give the line that records it. Write the chosen option out in full, for
  example 'Warn, and record the expense' rather than 'A', so it reads
  without the report. The `--` lets an answer start with a dash:

  ```sh
  fid answer --actor human:<name> -- <task> '<their answer>'
  ```
