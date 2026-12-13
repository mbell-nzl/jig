# Brief: `build`, how a builder works (slice 3)

Written by gpt-6.1-sol in a fresh session; reviewed by GPT-6.3 Astra and a
fresh Claude Opus 5.5 session with `review-skill`. Follow `AGENTS.md`.
Sources are under `/home/mark/projects/external` (written `external/`).
Invocation: may trigger on its own when implementing a task, feature or
fix; not for questions, reviews or planning.

## Job

The builder's habits for one task: read the brief, stay in scope, test what
the task promises, verify before claiming, and report. It replaces a
standalone `tdd` skill and the "builder habit" slot. Its testing section is
the kit's one home for testing rules; `review-test-adequacy` points to it.

## Read first

- fid's `docs/reset/2026-12-13-jig-skills-review.md`: decision 2 and the
  evidence behind it (16 major test-adequacy findings in 89 tasks, nearly
  all "a promised behaviour has no failing test", not red/green order).
- fid's `loops/prompts/builder.md` and `AGENTS.md` ("How we work",
  "Evidence"): the habits this generalises, in `/home/mark/projects/fid`.
- `external/mattpocock-skills/skills/engineering/tdd/` (with `tests.md` and
  `mocking.md`): the anti-patterns.
- `external/cursor-plugins/pstack/skills/tdd/SKILL.md`: when red/green is
  worth it and when it isn't.
- `external/superpowers/skills/verification-before-completion/SKILL.md` and
  `external/superpowers/skills/test-driven-development/writing-good-tests.md`.
- `external/cursor-plugins/pstack/skills/principle-test-behavior-not-implementation/SKILL.md`
  and `.../principle-prove-it-works/SKILL.md`.
- This repo's `skills/review-test-adequacy/SKILL.md`.

## Decided (decision 2)

1. **Scope:** one task, one PR. Read the brief and its criteria first.
   Stop and ask (in the project's way) when an unsettled product or design
   decision blocks you, as early as you can see it coming. Discoveries
   outside the task go under "Left over", not into the change.
2. **Testing section:**
   - write the failing test first where a cheap seam exists; skip red/green
     for wiring and configuration;
   - every behaviour the task promises maps to a test that fails when the
     rule is removed;
   - for high-risk work, a bounded mutation sweep: one temporary mutation
     per behaviour-bearing change (never an edit to tracked files), and a
     test for every survivor;
   - the anti-patterns: implementation-coupled tests, tautological
     assertions, mock drift, writing all tests before any code;
   - never weaken or delete a test to get green.
3. **Checks:** targeted tests while working; the full checks once, after
   the last commit; a command that didn't finish didn't pass.
4. **Verify before claiming:** report only what you observed in this
   session, with each command and its last output line; report failures as
   failures.
5. **The report** (the PR description): what changed and why, what to read
   first, risk level, each command with its last output line, decisions
   and deviations, and a "Left over" section (one bullet per discovered
   task, or "None.").
6. **People decide:** the builder never merges, pushes to `main` or
   force-pushes.

Also trim `skills/review-test-adequacy/SKILL.md` so it points to this
skill's testing section where the two say the same thing, keeping what is
specific to reviewing.

## With fid

Run the full checks through `fid check` with your hold, after the last
commit. Park with `fid park --waiting "<question>"` when blocked. Under the
loop, its prompt supplies the hold, the report path and the answers file;
follow it.

## Leave out

Language-specific commands (the project's AGENTS.md names them);
debugging method (`diagnose`); reviewing (the reviewer).

## Done when

`SKILL.md` and `SOURCES.md` exist, `review-test-adequacy` points to the
testing section, and the PR lists which lines of fid's `builder.md` the
skill now covers, so slice 5 can shorten the prompt.
