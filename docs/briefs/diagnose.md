# Brief: `diagnose`, finding the cause of a bug (slice 3)

Written by gpt-6.1-sol in a fresh session; reviewed by GPT-6.3 Astra and a
fresh Claude Opus 5.5 session with `review-skill`. Follow `AGENTS.md`.
Sources are under `/home/mark/projects/external` (written `external/`).
Invocation: may trigger on its own when something is broken, failing,
flaky or slow; not for new features.

## Job

A disciplined loop for hard bugs, flaky tests and performance regressions:
build a feedback loop that goes red, reproduce and shrink, test one
hypothesis at a time, fix the root cause, and leave a regression test. It
refreshes Mark's V1 `diagnose`.

## Read first

- `/home/mark/projects/agentic-coding-project-starter-kit/project-docs/skills/diagnose/SKILL.md`:
  Mark's V1 skill.
- `external/mattpocock-skills/skills/engineering/diagnosing-bugs/SKILL.md`
  (its phases) and its `scripts/`.
- `external/superpowers/skills/systematic-debugging/` (`SKILL.md`,
  `root-cause-tracing.md`, `condition-based-waiting.md`,
  `find-polluter.sh`).
- `external/cursor-plugins/pstack/skills/principle-fix-root-causes/SKILL.md`
  and `.../principle-attack-the-premise/SKILL.md`.
- fid's `docs/reset/2026-12-13-jig-skills-review.md`: the map's "Debug" row.

## Decided

1. **A loop that goes red first.** No hypothesis before there is a fast,
   repeatable way to see the bug.
2. **Reproduce, then shrink** the case until every part matters.
3. **One hypothesis at a time,** each with a prediction stated before the
   experiment, and question the premise when predictions keep failing.
4. **Fix the root cause,** not the symptom; say why the symptom appeared
   where it did.
5. **Leave a regression test** under `build`'s testing rules, which this
   skill points to.
6. **Flaky tests:** wait on conditions, not time; find the test that
   pollutes shared state.
7. **Performance:** measure before and after, with the same command.
8. **Clean up** temporary instrumentation, and report the cause, the
   evidence, the fix and the test.

## With fid

A failed check's receipt (`fid show <task>`: the check's last output lines)
is the starting evidence. A bug outside the current task goes under "Left
over" for the loop to file.

## Leave out

General testing rules (`build`); language-specific debuggers beyond a
pointer to the project's own tools.

## Done when

`SKILL.md` (with the flaky-test and performance branches disclosed if they
make it long) and `SOURCES.md` exist.
