# Retro with fid

Read this before gathering when the project uses fid.

## Read a copy

`fid sql` refreshes the projection before querying it. Read on an isolated
copy, never the live ledger. Use orchestrate's
[fid-copy.sh](../orchestrate/scripts/fid-copy.sh): read its usage first,
then run it from the project's checkout with a fresh destination and an
absolute command or script path. It checks for writers and isolates the
copy's config, cache, pushes and GitHub access. If it refuses because the
ledger is in use, wait for an idle interval; report missing evidence if
one is unavailable. Run all later queries in that copy with its isolated
config and cache too.

Inspect the schema with `fid sql` before choosing columns. Start with
`review_rounds`, `questions`, `person_decisions`, `handoffs` and
`usage_sessions`; also inspect holds and check records. Keep the exact
queries, task, hold, check and round IDs, reviewed heads and the copy's
journal boundary with the report so another session can repeat the read.

Before reading judge payloads, read
[catch-up's With fid](../catch-up/SKILL.md#with-fid) for judge visibility.
For each hand-off, match its rounds in `.result.judge_rounds` from
`fid show <task> --json` on the copy and read each round's `sealed` field.
Use that view for judge evidence: write "sealed" instead of a sealed
verdict and leave that intervention's audit classification pending.

Gather review findings by class, hand-offs and rework, parked questions and
answers, refusals, holds, judge disagreements and usage. Match rounds by
task and hand-off; do not treat rounds on different heads as a disagreement.
Also gather interrupted holds and unsuccessful check results by task and
hold, including those with no hand-off. Read transcripts and command output
for refusals or stale and missing bindings that never entered the ledger.
State which records are unavailable; zero usage records means missing
measurement, not zero cost.

## Evaluation catch audit

An ordinary retro may gather its own evidence. For the evaluation, give
the evidence, stretch's scope and copy's journal boundary to a fresh
session to classify each intervention.

Inventory every fid intervention in the stretch, including refusals, stale
or missing bindings, holds (including interrupted work), unsuccessful
checks, judge disagreements and rework rounds. Give each its own row, even
if it does not qualify as a repeated class:

| Intervention and task/hold/check/round/hand-off | What happened | Kit alone: yes / no / unknown | Evidence and limit |
|---|---|---|---|

The comparison keeps the same reviewer, CI and AGENTS.md and removes fid.
Name the layer and observed evidence for each answer. A reviewer finding a
defect shows detection; it does not show that an unanswered finding or
stale approval would have blocked completion. An existing written rule
alone does not prove a catch. Use unknown when the evidence cannot settle
the comparison. Mark audit coverage and missing records explicitly, and
leave the rows easy for the person to spot-check.

## After list approval

File backlog items in their target repository's ledger as agent-created
tasks needing the person's `fid accept`. Friction caused by fid belongs
in fid's own repository's ledger. If a target has no reachable ledger,
retain its items as a list naming that repository.
Use [plan-work](../plan-work/SKILL.md) for filing, criteria and lanes.
Retain the returned task IDs in the report and use
[catch-up](../catch-up/SKILL.md) for the person's filled accept commands.
Stop with those tasks awaiting the person; this skill does not build them.
