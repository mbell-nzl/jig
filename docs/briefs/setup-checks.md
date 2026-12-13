# Brief: `setup-checks`, the quality bar and the checks (slice 2)

Written by gpt-6.1-sol in a fresh session, after `create-verify` has
merged; reviewed by GPT-6.3 Astra and a fresh Claude Opus 5.5 session with
`review-skill`. Follow `AGENTS.md`. Sources are under
`/home/mark/projects/external` (written `external/`). Invocation: by name
only.

## Job

At a project's start, and whenever it gains a new surface, set its quality
bar with the person and turn it into checks that run the same way locally
and in CI. With fid, map those checks into `.fid.toml`.

## Read first

- fid's `docs/reset/2026-12-13-jig-skills-review.md`: decisions 1 and 5
  (its minor items 2 to 4).
- `external/osmani-agent-skills/skills/constraint-driven-development/SKILL.md`:
  detect before asking, four questions each with a default, recording the
  bar, installing what each dimension needs, guarding the bar, ratchets.
- fid's own setup as a worked example: `.fid.toml`, `Makefile`,
  `.github/workflows/ci.yml` and `docs/specs/04_TRD_CONFIG.md` in
  `/home/mark/projects/fid`.
- The merged `create-verify` skill in this repo.

## Decided

1. **Detect first.** Read the project's existing commands, CI and test
   setup, and ask the person only about what you can't observe.
2. **Each quality dimension is recorded once** in
   `docs/quality-bar.md` (the project's AGENTS.md points to it): the
   dimension, its number where it has one, and the check that enforces
   it. Suggest a default when the person has no number in mind.
3. **Checks are commands** the project already runs (make targets or its
   task runner) and the same commands run in CI. Repeatable
   `verify-<app>` journeys become one of the checks.
4. **Changing a check's definition needs the person's approval.** The
   skill writes that rule into the project's AGENTS.md.
5. **Guard the bar:** where a check can catch a weakened bar (new
   suppressions, skipped tests, lowered thresholds), add the check;
   otherwise note it for review.
6. **Rerun** when the project gains a new surface.
7. **The person's own steps** (for example, making CI jobs required in the
   repository's settings) are listed with the exact commands.

## With fid

Map each check into `.fid.toml` `[checks.<name>]`, set which lanes require
it, and list the paths that raise a change's lane (`[lanes.*].paths`).
`.fid.toml` changes are always Assured in fid, which enforces decision 4.
Confirm keys against `docs/specs/04_TRD_CONFIG.md`.

## Leave out

Writing the verify skill (`create-verify`); CI provider specifics beyond
GitHub Actions; performance budgets beyond recording them.

## Done when

`SKILL.md` and `SOURCES.md` exist, and the PR shows the `quality-bar.md`
and the `.fid.toml` section the skill would write for a small Python CLI.
