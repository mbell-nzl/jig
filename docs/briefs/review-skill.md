# Brief: `review-skill`, the reviewer profile for skills (slice 0)

Written by gpt-6.1-sol in a fresh session; reviewed by GPT-6.3 Astra and a
fresh Claude Opus 5.5 session with the existing `review-code` profile,
because this profile doesn't exist yet. Follow `AGENTS.md`. Sources are
under `/home/mark/projects/external` (written `external/` below).

## Job

A reviewer profile, `skills/review-skill/SKILL.md`, that the jig reviewer
runs on a PR adding or changing a skill. It judges the skill against jig's
conventions and the skill's brief. Every other skill in v0.1.0 is reviewed
with it, so it is written first.

## Read first

- `agents/reviewer/AGENT.md`: how the reviewer loads profiles, the
  severities, the verdict and the output. The profile fits that procedure;
  it doesn't change it.
- `skills/review-code/SKILL.md` and `skills/review-test-adequacy/SKILL.md`:
  a profile's shape and length.
- `AGENTS.md`: the conventions under "Writing a kit skill".
- `external/mattpocock-skills/skills/productivity/writing-for-agents/SKILL.md`
  and its `SKILL-MECHANICS.md`: context pointers, the information ladder,
  completion criteria, leading words, negation, no-ops, single source of
  truth.
- `external/anthropic-skills/skills/skill-creator/SKILL.md`: how a
  description decides triggering.
- fid's `docs/reset/2026-12-13-jig-skills-review.md`, "Decisions taken".

## What the profile checks

Each check names what a finding quotes and what fix it proposes.

1. **The brief.** Every decision in the skill's brief is carried out and
   nothing contradicts it; nothing outside the brief's scope is added.
2. **Without fid.** The core needs only git, the project's commands and
   the harness; fid's steps are all in "With fid", and the skill reads
   correctly with that section deleted.
3. **Description and invocation.** It says when to use the skill and when
   not to; the invocation setting matches convention 4; the name avoids the
   built-in names in convention 8.
4. **Steps.** Each ends on a criterion an agent can check; material only
   some runs need is behind a pointer; nothing a later step needs is
   hidden.
5. **Every sentence earns its place.** No-ops (instructions the model
   already follows), prohibitions with no positive target, restated facts
   the environment already holds.
6. **One home per rule.** A rule another kit skill owns is pointed to, not
   repeated.
7. **People decide.** Nothing has an agent approve, merge, waive, push to
   `main` or delete outside its task.
8. **Plain words and length.** Short sentences; about a minute to read.
   Length is a signal for judgement, not a gate.
9. **`SOURCES.md`.** Each source has a commit and licence, what was taken,
   and what was changed and why; licences are compatible.

## Also

- Add the profile to the README's reviewer table, and to `AGENT.md` only
  where it lists profiles.
- Try it once on `skills/review-test-adequacy/SKILL.md` as if that were a
  new skill, and put the findings in the PR. They show the profile works;
  they are not fixes for this PR.

## Leave out

Any change to the reviewer's procedure, severities or verdict; any check a
tool could run better (for example YAML syntax), which belongs in a check
later.

## Done when

The profile and its `SOURCES.md` exist, the README and `AGENT.md` list it,
and the PR shows the trial review.
