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
method).

When an approval and a merge go together, give one line that merges only
if the approval printed its documented success line and, where a merge
judge's verdict is sealed until the approval, that verdict on the version
being merged says merge. Otherwise the line stops before merging and says
why. If it stops on the judge, open your next message with the judge's view.

```sh
<approval command> | grep '^<its success line>' && <judge check> && <merge command>
```

Match the success line exactly from its start, its fixed text taken literally,
not as a substring, so "Not approved" can't pass. Leave out `-q`, so the
person sees it. `grep` reads only standard output, so check the line goes
there. An approval cancelled at its prompt can still exit 0, so plain `&&`
doesn't gate the merge. Leave out the judge check where there is no judge.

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
  IDs.
- Give the person's fid commands with their actor and a facts-only reason.
  `fid approve` prints only `✓ Approved <task> · decision <id>` to standard
  output, and `fid show <task> --json` gives the current hand-off as
  `.result.handoff.id`. When `fid show <task>` lists a merge judge round
  for the current hand-off, the gated line is:

  ```sh
  fid approve <task> --actor human:<name> --reason '<facts>' | grep '^✓ Approved <task> · ' && fid show <task> --json | jq '.result as $r | ([($r.judge_rounds // [])[] | select(.handoff_id == $r.handoff.id)] | last | .verdict // "") as $v | if $v == "MERGE" then empty else ("Not merged: the merge judge on this hand-off says \(if $v == "" then "nothing yet (sealed or missing)" else $v end).\n" | halt_error(1)) end' && gh pr merge <n> --repo <owner/repo> <merge method> --match-head-commit <sha>
  ```

  With no judge round, leave out the `fid show … | jq …` step. The others:

  ```sh
  fid epic approve <epic> --actor human:<name> --reason '<facts>'
  fid done <epic> --actor human:<name> --reason '<facts>'
  fid accept <id> --actor human:<name> --reason '<facts>'
  ```

- A merge judge's verdict stays sealed until the person's first call on the
  hand-off: an approval, a `fid hold` or an observed merge. Say that it's
  sealed and that the gated line checks it. Once the line has run, read the
  verdict with `fid show <task>` for your next message.
- When the person settles a design call that answers a parked question,
  give the line that records it. Write the chosen option out in full, for
  example 'Warn, and record the expense' rather than 'A', so it reads
  without the report. The `--` lets an answer start with a dash:

  ```sh
  fid answer --actor human:<name> -- <task> '<their answer>'
  ```
