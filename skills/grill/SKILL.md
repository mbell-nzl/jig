---
name: grill
description: Interview me about what to build and why, settling design decisions and recording them as we go. Use when named before planning; not for task breakdown or implementation.
disable-model-invocation: true
---

# Grill

## Start

Read [own-words](../own-words/SKILL.md) for the opening restatement. Wait
for the person's correction or confirmation; revise until agreed.

Show progress on every message; the decision message's label carries it.
Before mapping, use `0 settled; total not mapped yet`. Update totals as the
tree changes; detail replies keep the same decision number.

## Find the next decision

Read relevant code, docs, history, decisions and glossary terms. Look up
facts yourself. Surface contradictions; distinguish current behaviour from
the person's intended change.

Map decisions as a tree of dependent choices. Ask the most foundational open
decision whose prerequisites are settled. Update the tree after every answer,
reopening affected choices if needed.
Probe conventional answers such as "scalable" for the outcome the person
actually wants. Use concrete scenarios to expose unclear terms or boundaries.

## Ask one decision per message

Write these inline in the conversation, outside question tools:

1. Label `Decision N of M — <title>`, separate from preceding information.
2. Explain how the thing works first, in plain words.
3. Give the options, each with what it gets and costs. Include full examples
   wherever output matters.
4. Give your pick and why, with a rough confidence and what is uncertain.
   Say whether it is the ideal or just how things work today.
5. Under the decision, list minor items as **Settled unless you veto**.
   Keep this short; a choice that changes the design needs its own decision.
6. End with the single decision question on its own line. Wait for an answer.

A request for detail is not an answer. Explain, then ask that same decision
again. Keep it open until the person chooses.

## Save each answer

On the first decision, list the decisions file under **Settled unless you veto**.
Use the person's named file. Otherwise propose the project's existing log,
or `docs/decisions/<YYYY-MM-DD>-<topic>.md` if none exists, so they can name
another file.

Before asking the next decision, record the settled choice and reason in
that file. Update an ADR when an architecture choice changes, and the
glossary when a term changes. Before writing, read [recording.md](recording.md)
for locations and formats.

## Finish

When no decision remains open, show all decisions settled and restate the
shared understanding: outcome, who benefits, why, success, constraints and
scope. Ask for an explicit yes. Corrections reopen the relevant decisions;
silence or delegation does not confirm the summary.

Done means every decision is recorded and the person confirms the summary.
Save that summary with the decisions. Until then, work only on the interview
and its design records. Tell the person the next step is `plan-work`, then
stop; planning starts when they ask for it.

## With fid

Before mapping decisions, run `fid status` and note the tasks waiting for
the person in its **NEEDS YOU** items, including their parked questions.

If a decision answers a task's parked question, give the person the command
to record it against that question; the person runs it:

```sh
fid answer --actor human:<name> -- <task> '<settled answer>'
```

Check `fid answer --help` for the installed flags, and fill in the task,
answer and actor with shell-safe quoting. `plan-work` files the settled design.
