# Brief shapes

Replace the prompts with the project's facts. Use a stable local name when
there is no tracker ID.

With a tracker, omit Status, Approval, Blocked by, Risk, Criteria and
How we'll know it worked from the briefs. Keep likely paths and risk reasons
in the plan shown at hand-over. Use "Slices" with only IDs and titles.
Refer to tracker criteria by ID or reference in a task brief's test mapping.

After a task is done or an epic closes, move lasting material to the
project's specs or decisions and delete its brief in a later docs change.
Reviewers need it in the work PR. Git keeps the old version.

## Epic: `docs/briefs/<epic>.md`

```markdown
# Epic: <name>

Status: Draft, awaiting <person>'s approval.
<After approval, record the person, date and approval reference.>

## Goal
<The goal in your own words.>

## Why
<Who needs this, what is wrong today, and why this outcome matters.>

## Design and shared limits
<With a tracker only: the design, reasons for choices and constraints that
several tasks share. Omit the section if there are none.>

## Slices, in order
<For each task: name or ID, what it delivers, blocked by (or none),
likely paths, risk level and why, criteria with how each is checked,
why it stays whole if unusually large, and a task-brief link only when
needed. End with how many PRs the person must merge.>

## How we'll know it worked
<Numbered validations of the whole epic's outcome, using the fields below.>

## Out of scope
<Deliberate exclusions.>

## Decision index
<Decision title, short result and link to its recorded reasoning.
Keep the detail at its existing home.>

## Open decisions
<Optional; omit this section when there are none. Record unresolved
questions, including those not yet sharp enough for a decision task.>
```

For each validation, state the promised outcome, who checks it and when,
the starting state, the command or linked journey/recipe, the expected
result and where evidence will be kept. A journey reference names its
feature file and entry point. A person's recipe gives repeatable actions
and the pass result. An unmet precondition is blocked, not a pass.

Use task criteria to check each slice; use epic validations to check that
the slices work together and deliver the goal. Include both qualifying and
non-qualifying cases for a conditional promise. Reuse existing checks and
journeys. If one is missing, name the task that will supply it, its intended
command or recipe path, and its pass result; mark it planned until it exists.

For decision tasks, replace delivery criteria with the question to settle,
what blocks it, and where the agreed answer and reason must be recorded.
Tell the person to run `/grill` (`$grill` in Codex) next, then stop. Read
[grill](../grill/SKILL.md) when starting the interview. Return to planning
after those decisions settle, before creating any build task.
Keep questions not yet sharp enough to ticket under Open decisions in the
epic brief. The decision-only plan stays awaiting those answers; it must
not imply that building is ready.

## Task: `docs/briefs/<task>.md`, only when needed

Read [build's Testing section](../build/SKILL.md#testing) when choosing the
tests below; that skill owns test quality and the builder's test procedure.

```markdown
# Brief: <task and title>

Approval: awaiting <person>; after approval, record who, when and reference.
Epic: <name and link to its brief, if any>. Blocked by: <tasks or none>.
Risk: <level and why, including the likely paths that require it>.
Stop and ask when unsure; bring an unsettled choice or a conflict with this
brief to the person instead of guessing.

## Why
<The problem this task solves and its part in the epic.>

## Read first
<Files, decisions and interfaces the builder needs.>

## Approved design
<Label proposed until approval. Record the chosen behaviour, interfaces,
constraints and interacting rules. Where behaviour can fail, name the
failures and expected results, or link the project's rule and give this
task's exceptions. Link existing decisions for reasons.>

## Criteria
<Observable outcomes, each with an action and pass result.>

## Tests that must exist
<Each promised behaviour -> named test and boundary -> what it asserts,
and why that test fails without the behaviour. Name the owning test path.>

## Out of scope
<What this task must leave to other tasks or future work.>
```

For a docs task that needs a brief, map its promises to a document check or
a person's comparison recipe that would expose the missing change. Do not
invent a product test for prose. Keep the mapping under **Tests that must
exist** so the builder can find every proof obligation in the same place.
