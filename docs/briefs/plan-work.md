# Brief: `plan-work`, epics, tasks and briefs (slice 1)

Written by gpt-6.1-sol in a fresh session; reviewed by GPT-6.3 Astra and a
fresh Claude Opus 5.5 session with `review-skill`. Follow `AGENTS.md`.
Sources are under `/home/mark/projects/external` (written `external/`).
Invocation: may trigger on its own when the person asks to plan a feature
or break work into tasks; not for a one-line fix.

## Job

Turn an understood goal (usually after `grill`) into an epic: a written
epic brief, ordered tasks with testable criteria, task briefs where
criteria can't carry the design, and the validations that show the epic
worked.

## Read first

- fid's `docs/reset/2026-12-13-jig-skills-review.md`: decision 4, and
  Mark's note that an epic's validation and verification items are a
  quality pillar.
- fid's `docs/briefs/README.md`, and two real briefs:
  `docs/briefs/FID-7f7dec.md` (a design brief) and
  `docs/briefs/FID-4af2a7.md` (a docs brief).
- `external/mattpocock-skills/skills/engineering/to-spec/SKILL.md`,
  `.../to-tickets/SKILL.md` and `.../wayfinder/SKILL.md` (decision tickets
  for foggy work).
- `external/osmani-agent-skills/skills/planning-and-task-breakdown/SKILL.md`
  and `external/superpowers/skills/writing-plans/SKILL.md`.
- `external/cursor-plugins/pstack/skills/principle-sequence-verifiable-units/SKILL.md`
  and `.../principle-migrate-callers-then-delete-legacy-apis/SKILL.md`.
- V1's `task-pack` and `validation-contract` in
  `/home/mark/projects/agentic-coding-project-starter-kit/project-docs/skills/`.
- With fid: `/home/mark/.claude/projects/-home-mark-projects-fid/orchestration/file-pretrial-epics.sh`,
  a real filing script.

## Decided (decision 4, B, and its minor items)

1. **Every epic gets a brief**, at `docs/briefs/<epic>.md`:
   - the goal, restated in the agent's own words (`own-words`);
   - why;
   - the slices in order, with what blocks what;
   - how we'll know it worked: the validations, each with how it is
     checked (a check that runs, a journey from `verify-<app>`, or a
     person's pass with a recipe);
   - what's out of scope;
   - an index of the decisions made.
2. **A task gets its own brief only when its criteria can't carry the
   design**: a design choice, risky work, or several interacting rules.
   Its shape: a header (who approved it, its epic, its risk level and why,
   and "stop and ask when unsure"), Why, Read first, the approved design,
   the criteria, **Tests that must exist** (each promised behaviour mapped
   to a test that fails without it), and out of scope.
3. **Briefs reach `main` before anyone builds from them.**
4. **Foggy work:** if the goal is too unclear to slice, first create
   decision tasks (wayfinder), each settled through `grill`, before any
   build task exists.
5. **A planning checklist** the skill applies before handing over:
   - every criterion is testable;
   - check which paths each task will touch and whether they raise its
     risk level;
   - do the refactoring that makes the change easy first;
   - stage wide renames: add the new name, move callers, remove the old.
6. **The person approves** the epic before work starts.

## With fid

File the epic and its tasks: `fid issue create` for the epic and each task
(lane, sequence, spec path), `fid issue ac add` for criteria, and
`fid epic validation add` for validations. The lane floor comes from
`.fid.toml`'s path lists; set the lane to at least the floor. The person
approves with `fid epic approve`; give them the command. Confirm each
command's flags with `fid <command> --help`.

## Leave out

Building anything; the interview itself (`grill`); quality-bar setup
(`setup-checks`).

## Done when

`SKILL.md` (with the brief shapes in a disclosed file if they make the body
long) and `SOURCES.md` exist, and the PR shows an epic brief the skill
would produce for a small invented feature.
