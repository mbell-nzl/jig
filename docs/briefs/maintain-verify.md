# Brief: `maintain-verify`, keeping `verify-<app>` honest (slice 2)

Written by gpt-6.1-sol in a fresh session, after `create-verify` has
merged; reviewed by GPT-6.3 Astra and a fresh Claude Opus 5.5 session with
`review-skill`. Follow `AGENTS.md`. Sources are under
`/home/mark/projects/external` (written `external/`). Invocation: by name
only.

## Job

A periodic pass over a project's `verify-<app>` skill and its feature map:
read each feature's source, drive every feature live, fix drift in the
map or harness, and report product regressions. Mark asked for a first
version now so it isn't forgotten; it will improve once kauri's map goes
stale for real.

## Read first

- fid's `docs/reset/2026-12-13-jig-skills-review.md`: decision 5 and
  Mark's change to its minor item 4.
- `external/cursor-plugins/pstack/skills/maintain-verification-skill/SKILL.md`:
  the shape this adapts.
- The merged `create-verify` skill in this repo: the layout it writes.

## Decided

1. **Outcomes:** clean (nothing to ship), changed (one PR of proven
   corrections) or blocked (say exactly what blocked it).
2. **Edit scope:** only the verify skill's own folder: `SKILL.md`, the
   feature map and its helper scripts. Never product code.
3. **The pass:** locate the skill (ask if there are several; point to
   `create-verify` if there are none); tidy the map's index; read each
   feature's source for drift (one fresh read-only session per feature when
   the harness offers them and the person has asked for them, otherwise one
   at a time); drive every feature live, keeping pstack's three invariants
   (doctor before driving, evidence survives cleanup, nothing outlives its
   run); triage each gap as map drift, harness gap or product regression;
   ship or stop.
4. **Product regressions** are reported to the person, never fixed in the
   map's wording.
5. **When to run:** after a feature changes, when a journey fails in a
   check, or before an epic's validations are verified.

## With fid

Report each product regression as a task for the person to accept, and
name the tasks in the PR.

## Leave out

Formal verification; generating a skill from scratch (`create-verify`).

## Done when

`SKILL.md` and `SOURCES.md` exist, and the PR walks through what one pass
would do on the example feature map in pstack's references.
