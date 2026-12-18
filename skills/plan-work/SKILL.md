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
questions, blockers and required answers. Skip step 3 and go to step 4 with
those tasks. Tell the person to run `/grill` (`$grill` in Codex) next, then
stop. Read [grill](../grill/SKILL.md) when starting the interview. Return to
planning after those decisions settle, before creating any build task.

Otherwise, write small, independently verifiable slices, each fit for one
builder session and one PR. Finish with explicit blockers, criteria and
epic validations.

## 3. Check the plan

- Each criterion has an action and an observable pass result.
- Each task lists likely paths and a risk level justified against them.
- Enabling refactoring comes first; a wide rename adds the new name,
  moves callers, then removes the old name.
- Each slice leaves checks passing, with blockers enforcing the order.
- Every part of the goal has a validation: a check, `verify-<app>` journey
  or person's recipe. Missing ones have an owning task; "all tasks done"
  alone proves no outcome.

Resolve gaps in the plan before handing it over.

## 4. Hand over

Label drafts awaiting approval; record who approved only after they do.
Commit the briefs on a branch and open a PR the project's way. Present the
PR, brief paths, tasks, validations and open questions for the person's
approval, with the exact merge command for that PR. Briefs must reach
`main` before anyone builds from them. End at planning with both gates
explicit.

## With fid

Before filing, confirm flags with `fid issue create --help`,
`fid issue ac add --help`, `fid epic validation add --help` and
`fid epic approve --help`.

Use `fid issue create` for the epic and tasks. Set `--spec-md` to each
brief; simple tasks use the epic brief. Give tasks their epic, lane and
sequence. Read policy from the committed `.fid.toml` at local
`origin/<default branch>`. Set the lane at least to the highest floor
across likely paths: configured path floors; Assured for `.fid.toml`,
`.github/workflows/**` and every check's `defined_by` paths; Standard for
unmatched ordinary paths.
When a docs-only task's configured floor is Routine, it gets no code review.
Raise it to Standard when its content changes what the project does, such
as specs, security or quality rules, or runbooks, so a reviewer checks it
against the brief. A higher floor stands. Raising a lane is allowed; only
the person lowers one.
Use sequential scheduling to enforce the planned order.

Add each task's criteria with `fid issue ac add`, and each epic validation
with `fid epic validation add`. Use a `check:<name>` defined in that same
policy, or `human` with a project-relative recipe for journeys or a
person's pass. Use agent attribution and stable retry keys; retain IDs in
the plan. Check filed records against the briefs.

Give the person the filled command; they run it in their terminal:

```sh
fid epic approve <epic-id> --actor human:<name> --reason '<why this plan is ready>'
```
