# Brief: `own-words`, did that land? (slice 1)

Written by gpt-6.1-sol in a fresh session; reviewed by GPT-6.3 Astra and a
fresh Claude Opus 5.5 session with `review-skill`. Follow `AGENTS.md`.
Sources are under `/home/mark/projects/external` (written `external/`).
Invocation: by name only.

## Job

A tiny skill with two uses, both checking that the person and the agent
understand each other:

- **`/own-words`:** the agent restates, in its own words, what it thinks
  the person's goal is and what problem they're solving, then asks what it
  got wrong.
- **`/own-words last`:** the agent re-pitches its own last message in plain
  words: a little context first, no jargon, shorter. This is the "plain
  re-pitch command" from decision 1, folded in so the kit has one name for
  it.

## Read first

- fid's `docs/reset/2026-12-13-jig-skills-review.md`: decision 1 and the
  map's "Align: did that land?" row.
- `external/cursor-plugins/pstack/skills/in-your-own-words/SKILL.md` and
  `.../bro/SKILL.md`.
- `external/mattpocock-skills/skills/productivity/wait-what/SKILL.md`: use
  the project's glossary terms when it has one.

## Decided

1. Both uses are short: the skill body fits on one screen.
2. The restatement names the goal, the problem, and anything the agent is
   unsure of, as a question.
3. The re-pitch keeps every fact and decision from the original and drops
   only jargon and length; it uses the project's glossary terms when a
   glossary exists.
4. `grill` and `plan-work` point here for their restatement step; this
   skill owns the wording rules.

## With fid

None. Omit the section.

## Done when

`SKILL.md` and `SOURCES.md` exist, and the PR shows one example of each use
on a short invented exchange.
