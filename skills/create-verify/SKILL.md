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

Finish with startup and driver instructions. If either is blocked, report
the obstacle and mark any output draft.

## 2. Write the app skill

Write `.agents/skills/verify-<app>/SKILL.md` with a lowercase, hyphenated
app name. Link `.claude/skills/verify-<app>` to
`../../.agents/skills/verify-<app>`; report conflicts instead of replacing
existing paths. Set `name: verify-<app>`. Its description names the app,
surfaces and when to use it, and says it **launches and drives the app**
so Claude Code's `/run` can find it.

Set `disable-model-invocation: true` and write `agents/openai.yaml` with only:

```yaml
policy:
  allow_implicit_invocation: false
```

Use real commands and handles, with no placeholders:

| Section | What it must give the next agent |
|---|---|
| Launch | Preparation and startup from empty scratch data, migrations, seeds and a bounded wait for usable state. |
| Doctor | Read-only instance, build, isolation and access checks before driving and whenever something looks wrong. |
| Drive | Read the feature index and chosen feature file; use its user commands or stable UI handles through the harness. |
| Evidence | A location outside disposable state; record feature, entry point, build, actions, results and side effects through a second read-only view. Use real user paths; mocks only at existing external boundaries. Observe actual dry-run effects. |
| Cleanup | Exact teardown of only this run's processes, sessions and scratch state, including failures. Keep evidence. |
| Helpers | Executable helpers with their invocations, or an explicit statement that none are needed. |

Finish when another agent can follow it without this interview.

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

Run Launch, Doctor, one mapped journey, Evidence and Cleanup. Confirm
evidence remains readable after teardown; only then call it ready. Report
other journeys as untried and any setup a stand-in supplied as unverified
on the real target. A blocked proof leaves a draft with its failure and
evidence location.

## With fid

Each mapped journey an epic depends on can become an epic validation
(`fid epic validation add`): check-backed if setup-checks made it a check,
otherwise a person's pass using the feature file as the recipe.

## 5. Hand over

Report skill, map, proven journey and surviving evidence paths. Point to
[setup-checks](../setup-checks/SKILL.md) to turn repeatable journeys into
checks, and [maintain-verify](../maintain-verify/SKILL.md) to keep the map
honest. Read the relevant file when continuing with either job.
