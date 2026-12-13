---
name: create-verify
description: Create a project's verify-app skill and feature map to launch and drive the real app. Use when the project has no such skill; use maintain-verify for an existing one. Not for setting checks or CI.
disable-model-invocation: true
---

# Create a verify skill

## 1. Interview the repo

Find the app's surfaces, startup commands, drivers, evidence and isolation
(ports, data, profiles) in code, docs and existing harnesses. Ask the person
only what the repo cannot show. Read only recipes for the chosen surfaces:

- [CLI and TUI](recipes/cli.md): terminal apps.
- [Service](recipes/service.md): HTTP apps and dependencies.
- [Web](recipes/web.md): browser interfaces.
- [GUI](recipes/gui.md): desktop and mobile interfaces.

If state cannot be isolated, say so in the generated skill's Launch and
Doctor, and have it ask the person before each run that drives shared
state. Ask before your own proof run too.
Finish with startup and driver instructions. If either is blocked, report
the obstacle and mark any output draft.

## 2. Write the app skill

Write `.agents/skills/verify-<app>/SKILL.md` with a lowercase, hyphenated
app name. Link `.claude/skills/verify-<app>` to
`../../.agents/skills/verify-<app>`; report conflicts instead of replacing
existing paths. Set `name: verify-<app>`. Its `description:` names the app
and surfaces and says it **launches and drives the app** to check a change
in the running app. Say when not to use it, too. Keep it on one line so
Claude Code's `/run` reads it in full.

Let the generated skill trigger on its own: omit
`disable-model-invocation` and `agents/openai.yaml`.

Use real commands and handles, with no placeholders. Each command must
work in a fresh shell; pass run handles explicitly. Where a handle differs
per run, name the command that prints it and pass that value explicitly.

| Section | What it must give the next agent |
|---|---|
| Launch | Preparation and startup from empty scratch data, migrations, seeds and a bounded wait for usable state. |
| Doctor | Read-only instance, build, isolation and access checks before driving and whenever something looks wrong. |
| Drive | Read the feature index and chosen feature file; use its user commands or stable UI handles through the harness. |
| Evidence | What to capture, where to keep it and the [Evidence rules](#evidence-rules) below. |
| Cleanup | Exact teardown of only this run's processes, sessions and scratch state, including failures. Keep evidence. |
| Helpers | Executable helpers with their invocations. Helpers taking a run handle reject an empty one. Say if none are needed. |

Finish when another agent can follow it without this interview.

### Evidence rules

- Record feature, entry point, build, actions, results and side effects.
- Confirm mutations and stored side effects through a second read-only
  view. For a read-only journey, compare the observed output with the
  expected result.
- Use real user paths; mocks only at existing external boundaries. For a
  dry run or test mode, observe what it skips instead of trusting its name.
- Store evidence outside disposable state, in a git-ignored path or
  outside the checkout.
- Exclude or mask secrets in every artifact, including failure logs and
  recordings; keep the action and observed result without secret values.

## 3. Seed the feature map

Write `features/README.md` inside the skill: baseline state, reset rules,
evidence conventions and index. Seed one file per user-facing feature,
starting with the main three to five where available; list known omissions.

Each file has a title, user-visible purpose, and four sections:
`Sub-features`, `How to get to it (user POV)`, `Driving it with <harness>`
(preconditions, exact actions and expected results), and `Gotchas`.
List supported entry points. End on the observable state proving it works.
Report missing seed data as a blocked precondition; keep the journey intact.
Finish when every index link resolves.

## 4. Prove it

Run Launch, Doctor, one mapped journey, Evidence and Cleanup. Compare the
observed result with the feature's expected end state and confirm evidence
remains readable after teardown; only then call the journey proven and the
skill ready.

Run Cleanup after every failed attempt too. Fix errors in the generated
skill and rerun. Report any end-state mismatch and keep the skill draft
until it is resolved. Leave a blocked draft only for obstacles you cannot
fix here, such as a missing tool, missing access or a product bug, with the
failure and evidence location.

Report other journeys as untried. A stand-in is a substitute for the real
target, such as a container in place of a fresh VM. List any setup it
supplied that the real target will not; those steps remain unverified on
the real target.

## 5. Hand over

Report skill, map, proven journey and surviving evidence paths. Point to
[setup-checks](../setup-checks/SKILL.md) to turn repeatable journeys into
checks, and [maintain-verify](../maintain-verify/SKILL.md) to keep the map
honest. Read the relevant file when continuing with either job.

## With fid

Offer the person epic validations for mapped journeys their epic depends
on (`fid epic validation add`). `setup-checks` runs after this skill; use
check-backed validations once it has made the checks, otherwise a person's
pass using the feature file as the recipe.
