# Brief: `grill`, the design interview (slice 1)

Written by gpt-6.1-sol in a fresh session; reviewed by GPT-6.3 Astra and a
fresh Claude Opus 5.5 session with `review-skill`. Follow `AGENTS.md`.
Sources are under `/home/mark/projects/external` (written `external/`).
Invocation: by name only.

## Job

Before anything is planned or built, interview the person until you share
one understanding of what to build and why, settling each design decision
with them. It replaces Mark's user-level `grill-with-docs`, which he is
removing, so it also records decisions in the project's docs as they land.

## Read first

- fid's `docs/reset/2026-12-13-jig-skills-review.md`: decision 3, and
  "Revisions after Mark's first read".
- `external/mattpocock-skills/skills/productivity/grilling/SKILL.md` (the
  design tree and its frontier; facts are the agent's job) and
  `.../engineering/domain-modeling/` (ADR and glossary formats).
- `/home/mark/.claude/skills/grill-with-docs/SKILL.md`: what Mark used,
  especially updating ADRs and the glossary inline.
- `external/osmani-agent-skills/skills/interview-me/SKILL.md`: a guess with
  a confidence, the gap between what someone wants and what they think they
  should want, ending on an explicit yes.
- V1's `domain-language-grill`:
  `/home/mark/projects/agentic-coding-project-starter-kit/project-docs/skills/domain-language-grill/SKILL.md`.

## Decided (Mark, decision 3 and his follow-ups)

1. **Start by restating** the goal and problem in the agent's own words
   (point to `own-words`), and wait for the person to correct it.
2. **Map the decisions as a tree** to know which are ready, but **ask one
   decision per message**, the most foundational ready one first.
3. **Each message shows progress** ("decision 3 of 10"), and the count
   updates as the tree grows.
4. **Each decision message:**
   - is labelled as a decision, separate from any information before it;
   - explains how the thing works first, in plain words;
   - gives the options inline in the message, each with what it gets and
     what it costs, including full examples where output matters (not in a
     question tool, which truncates them);
   - gives the agent's pick and why, and says whether the pick is the
     ideal or just how things work today;
   - ends with the question on its own line.
5. **Minor items** the agent would otherwise settle itself go in a short
   list under the decision, marked as settled unless the person vetoes.
6. **When the person asks for more detail,** explain it, then ask the same
   decision again. A follow-up question is not an answer.
7. **Facts are the agent's job.** Look them up (code, docs, history)
   instead of asking.
8. **Record each decision as it lands** in a running decisions file (the
   person names it, or `docs/decisions/<YYYY-MM-DD>-<topic>.md`), and update
   an ADR or the glossary when a decision changes an architecture choice or
   a term.
9. **Done** when no decision is left open and the person confirms the
   shared understanding. Nothing is built or planned before that; the next
   step is `plan-work`.

## With fid

When a decision answers a question a task parked, the person records the
answer in fid against that question (give them the command). The settled
design goes to `plan-work`, which files it.

## Leave out

Planning the work (that is `plan-work`); dispatching subagents, which
Mark asks for explicitly when he wants them.

## Done when

`SKILL.md` and `SOURCES.md` exist, the skill carries all nine decided
points, and the PR shows one example decision message written by the
skill's rules for an invented design question.
