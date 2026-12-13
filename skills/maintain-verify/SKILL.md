---
name: maintain-verify
description: Maintain an existing verify-app skill after a feature changes, a journey check fails, or before an epic's validations are verified. Not for creating one or fixing product code.
disable-model-invocation: true
---

# Maintain a verify skill

Edit only the chosen verify skill's folder: its `SKILL.md`, feature map
and helpers. Report product regressions to the person; keep the promised
behaviour in the map.

## 1. Locate and tidy

Find the project's `verify-<app>` skill, usually in `.agents/skills/`.
Resolve links to avoid counting one folder twice. If several remain, ask
which; if none, stop and point to [create-verify](../create-verify/SKILL.md)
to read instead.

Read the skill and `features/README.md`. Reconcile its index with the
feature files: fix missing, duplicate and dead entries. Finish with working
links and one entry per feature file. Keep known omissions visible.

## 2. Read every feature's source

For each feature, record a source-based summary, source paths, likely drift
with citations, and a live recipe. Use one fresh read-only session per
feature only when the harness offers them and the person asked for
subagents; otherwise read one at a time. These readers neither drive nor
edit.

Check drift citations and recent changes for omitted user features; require
a concrete source path before adding one to the pass. Finish with a source
summary and recipe for every feature, including confirmed omissions.

## 3. Drive every feature

Follow the app skill's Launch, Doctor, Drive, Evidence and Cleanup. For
evidence requirements, read [create-verify's Evidence rules](../create-verify/SKILL.md#evidence-rules).
Combine recipes where practical; use the app skill's shared instance or
fresh CLI sessions. Drive every feature even when source looks clean.

- Run Doctor before the first drive and on each fresh session. If anything
  fails or looks wrong, read [recovery.md](recovery.md) before continuing.
- After every cleanup, check that captured evidence remains readable at
  its named paths.
- Clean each drive's spent resources, including failed attempts. Keep a
  shared instance only while needed; tear down after the last proof,
  including repairs. Finish with nothing from this run left running.

Keep scratch notes outside committed files: per-feature source and live
coverage, entry points tried or untried, expected and observed results,
evidence paths and unmet prerequisites. A different entry point cannot
prove a skipped one.

## 4. Triage and prove corrections

- **Map drift:** correct descriptions only when source and live evidence
  establish intended behaviour; preserve unmet promises as regressions.
- **Harness gap:** repair the skill's instructions or helpers. For helper
  requirements, read [create-verify's app-skill contract](../create-verify/SKILL.md#2-write-the-app-skill).
- **Product regression:** report reproduction, expected and observed
  behaviour and evidence. Leave product repairs to another task.

Re-drive every corrected journey before shipping. If the intended behaviour
is unclear, ask the person and mark the pass blocked instead of rewriting
the expectation.

## 5. Ship or stop

Report coverage, regressions, surviving evidence and one outcome:

- **clean:** every feature has source and live coverage; nothing to ship.
  No branch or PR.
- **changed:** coverage is complete and corrections are proven. Re-read
  every changed file; put only verify-folder corrections in one PR for the
  person's review.
- **blocked:** coverage or safe shipment could not finish. No PR; name the
  obstacle, unfinished features and any unproven local edits.

Report regressions even when no skill files changed; coverage is not a
claim that the app passed.

## With fid

File each product regression as an agent-created task with its reproduction
and evidence. Name the task IDs in the report and any PR. Leave acceptance
to the person, giving the filled-in `fid accept <id> --actor human:<name>`
command.
