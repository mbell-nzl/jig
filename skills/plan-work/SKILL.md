---
name: plan-work
description: Plan a feature or break an understood goal into ordered tasks, briefs and validations. Not for a one-line fix, a design interview or building.
---

# Plan work

## 1. Ground the goal

Read the project's rules, agreed goal, decisions, relevant code, checks and
`verify-<app>` feature map, if present. Read
[own-words](../own-words/SKILL.md) to restate the goal in the epic brief.
List constraints and unresolved decisions.

## 2. Write the epic and tasks

Read [briefs.md](briefs.md) before writing `docs/briefs/<epic>.md` for every
epic. Keep simple tasks there; write a task brief only when criteria cannot
carry a design choice, risky work or interacting rules.

If decisions prevent slicing, write only decision tasks under the epic:
questions, blockers and required answers. Hand them over for
[grill](../grill/SKILL.md); read that file when starting an interview.
Return to planning after those decisions are settled, before creating any
build task.

Otherwise, write small, independently verifiable slices, each fit for one
builder session and one PR. Put enabling refactoring first. Stage
wide renames: add the new name, move callers, then remove the old name.
Finish with explicit blockers, criteria and epic validations.

## 3. Check the plan

- Each criterion has an action and an observable pass result.
- Each task lists likely paths and a risk level justified against them.
- Each slice leaves checks passing, with blockers enforcing the order.
- Every part of the goal has a validation: a check, `verify-<app>` journey
  or person's recipe. Missing ones have an owning task; "all tasks done"
  alone proves no outcome.

Resolve gaps in the plan before handing it over.

## 4. Hand over

Present brief paths, tasks, validations and open questions for the person's
approval. Mark drafts awaiting approval; record who approved only after
they do. Hand merging to the person: briefs must reach `main` before anyone
builds from them. End at planning with both gates explicit.

## With fid

Before filing, confirm flags with `fid issue create --help`,
`fid issue ac add --help`, `fid epic validation add --help` and
`fid epic approve --help`.

Use `fid issue create` for the epic and tasks. Set `--spec-md` to each
brief; simple tasks use the epic brief. Give tasks their epic, lane and
sequence. Set the lane at least to the highest floor across likely paths
in `.fid.toml`, including fid's Assured floor for `.fid.toml` and
`.github/workflows/**`.
Use sequential scheduling to enforce the planned order.

Add each task's criteria with `fid issue ac add`, and each epic validation
with `fid epic validation add`. Use a configured `check:<name>` or `human`
with a project-relative recipe for journeys or a person's pass. Use agent
attribution and stable retry keys; retain IDs in the plan. Check filed
records against the briefs.

Give the person the filled command; they run it in their terminal:

```sh
fid epic approve <epic-id> --actor human:<name> --reason '<why this plan is ready>'
```
