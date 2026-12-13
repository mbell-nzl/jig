# Brief: `invocation`, the setting in both harnesses (slice 0)

Written by gpt-6.1-sol in a fresh session; reviewed by GPT-6.3 Astra and a
fresh Claude Opus 5.5 session with `review-code`. Mark decided this change
on 2026-12-13, after the trial review in jig #5 surfaced it. Follow
`AGENTS.md`.

## Why

Convention 4 lets only `plan-work`, `build` and `diagnose` trigger on their
own, and says every other skill sets `disable-model-invocation: true`. That
key is Claude Code's, and Codex doesn't read it. Codex's setting is a file
beside the skill, `agents/openai.yaml`. Codex's bundled skill-creator
reference (codex-cli 0.177.1, `skill-creator/references/openai_yaml.md`)
says `policy.allow_implicit_invocation`: "When false, the skill is not
injected into the model context by default, but can still be invoked
explicitly via `$skill`. Defaults to true." So, as convention 4 is written,
every kit skill could trigger on its own in Codex.

Separately, `review-code` and `review-test-adequacy` were written before the
conventions and set neither.

## Read first

- `AGENTS.md`, convention 4.
- `skills/review-code/SKILL.md` and `skills/review-test-adequacy/SKILL.md`
  (frontmatter only).
- `docs/briefs/install.md`, to confirm that install copies whole skill
  folders, so `agents/openai.yaml` travels with each skill.

## Change

1. **`AGENTS.md`, convention 4.** A skill that runs only when named sets
   both, naming each one's harness:
   - Claude Code: `disable-model-invocation: true` in the frontmatter;
   - Codex: `agents/openai.yaml` in the skill's folder, containing exactly:

     ```yaml
     policy:
       allow_implicit_invocation: false
     ```

   Keep the convention about as short as it is now.
2. **`skills/review-code/` and `skills/review-test-adequacy/`:** add both
   settings. Change nothing else in those skills.

`review-skill`'s own `agents/openai.yaml` was written for jig #5 (commit
`d260f74`), but Mark merged #5 before it was pushed. The orchestrator
cherry-picks that commit into this PR, so all three profiles carry both
settings.

## Leave out

- The other findings of #5's trial on `review-test-adequacy` (the probe
  detail and its `SOURCES.md`), and the testing-rule split that `build`
  owns.
- `interface` or `dependencies` fields in `agents/openai.yaml`.
- A trigger test in either harness: the plan's validation 4 covers
  triggering at slice 5.

## Show in the PR

The convention's new wording, and each new or changed file parsed as YAML
(the frontmatter, and each `agents/openai.yaml`) with the values printed.

## Done when

Convention 4 names both settings, and `review-code` and
`review-test-adequacy` each carry both.
