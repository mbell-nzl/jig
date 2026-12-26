---
name: plan-work
description: Plan a feature or break an understood goal into ordered tasks, briefs and validations. Not for a one-line fix, a design interview or building.
---

# Plan work

## 1. Ground the goal

Read the project's rules, agreed goal, decisions, relevant code, checks and
`verify-<app>` feature map, if present. Read
[own-words](../own-words/SKILL.md) to restate the goal.
List constraints and unresolved decisions.

## 2. Write the epic and tasks

Read [briefs.md](briefs.md) for the plan's fields. Follow the project's rules
where they differ. With a tracker, keep each task's outcome, criteria, risk
level or lane, order, blockers and status, and the epic's validations there.
Use an epic brief for the goal and why, design and choices, shared limits
and exclusions. Name each slice by ID and title only. Skip it if the tasks
say everything. Without a tracker, write the full brief for every epic in
`docs/briefs/<epic>.md`. Write a task brief only when criteria cannot carry
a design choice, risky work or interacting rules.

If decisions prevent slicing, write only decision tasks under the epic:
questions, blockers and required answers. Skip step 3 and go to step 4 with
those tasks. Tell the person to run `/grill` (`$grill` in Codex) next, then
stop. Read [grill](../grill/SKILL.md) when starting the interview. Return to
planning after those decisions settle, before creating any build task.

Otherwise, write small, independently verifiable slices, each fit for one
builder session and one PR, including the work to prove it:

- Give an outcome its own slice when it could be built, tested and merged
  without the others, even if they share a criterion.
- Keep outcomes together when splitting them would leave something unsafe
  or untestable.
- When many rules or failure cases interact, simplify the design before
  slicing.
- Give a rule or code that several slices need one owner, ordered before its
  other users.
- Where behaviour can fail, name the failures to handle and the expected
  result, or link the project's rule. List the cases behind any "every",
  "any" or "never".

Finish with explicit blockers, criteria and epic validations.

## 3. Check the plan

Check criteria and validations wherever they live.

- Each criterion has an action and an observable pass result.
- For each task, the plan lists likely paths and justifies the risk level
  against them.
- Enabling refactoring comes first; a wide rename adds the new name,
  moves callers, then removes the old name.
- Each slice has its own pass result, is safe to merge by itself and leaves
  checks passing, with blockers enforcing the order. Where slices join, a
  named task tests them together.
- Each slice meets the project's size rules, if it has any. When one can't,
  bring the person a split or the decision needed.
- Every part of the goal has a validation: a check, `verify-<app>` journey
  or person's recipe. Missing ones have an owning task; "all tasks done"
  alone proves no outcome.

Resolve gaps in the plan before handing it over.

## 4. Hand over

Label drafts awaiting approval; record who approved only after they do.
If there are briefs, commit them on a branch and open a PR the project's
way. Present the tasks, validations and open questions for the person's
approval, with the PR, brief paths and exact merge command if applicable.
For build tasks, say how many PRs the person must merge and why any
unusually large slice stays whole. Say when no brief is needed. Before anyone builds, the person must approve
the epic and any briefs must reach `main`. End at planning with both gates
explicit.

## With fid

Before filing, confirm flags with `fid issue create --help`, `fid link add --help`,
`fid issue ac add --help`, `fid epic validation add --help` and
`fid epic approve --help`.

The fid issue is the tracker. Use `fid issue create` for the epic and tasks.
Give each task a summary of at most 500 characters in plain words saying
what is wrong, why it matters and what would change. Put likely paths and
lane reasons in the plan shown at hand-over. Give tasks their epic, lane
and sequence. Set `--spec-md` only when there is a brief; simple tasks
use the epic brief if present. Read policy from the
committed `.fid.toml` at local `origin/<default branch>`. Set the lane at
least to the highest floor across likely paths: configured path floors; Assured for `.fid.toml`,
`.github/workflows/**` and every check's `defined_by` paths; Standard for
unmatched ordinary paths.
When a docs-only task's configured floor is Routine, it gets no code review.
Raise it to Standard when its content changes what the project does, such
as specs, security or quality rules, or runbooks, so a reviewer checks it
against the task. A higher floor stands. Raising a lane is allowed; only
the person lowers one.
Use sequential scheduling to enforce the planned order and `fid link add`
with `blocks` for other blockers.

Add each task's criteria with `fid issue ac add`, and each epic validation
with `fid epic validation add`. Use a `check:<name>` defined in that same
policy, or `human` with a project-relative recipe for journeys or a
person's pass. Use agent attribution and stable retry keys. Check filed
records against the intended plan.

Give the person the filled command; they run it in their terminal:

```sh
fid epic approve <epic-id> --actor human:<name> --reason '<why this plan is ready>'
```
