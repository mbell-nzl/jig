# Brief: `catch-up`, how an agent reports to Mark (slice 4)

Written by a fresh Claude Opus 5.5 session; reviewed by GPT-6.3 Astra and a
separate fresh Opus 5.5 session with `review-skill`. Follow `AGENTS.md`.
Sources are under `/home/mark/projects/external` (written `external/`), and
the orchestrator's notes under
`/home/mark/.claude/projects/-home-mark-projects-fid/` (written `notes/`).
Invocation: by name only; `orchestrate` uses it for every report.

## Job

Bring the person up to date in one message they can act on without
scrolling back: what waits on them first, then what happened, then each
call with options, a pick, evidence and risk, and the exact commands to
run.

## Read first

- `external/cursor-plugins/pstack/skills/ketchup/SKILL.md` (the shape this
  adapts) and `.../bro/SKILL.md` (the voice).
- fid's `docs/reset/2026-12-13-jig-skills-review.md`: decision 7's minor
  item 1.
- How Mark wants reports, from the orchestrator's notes (read each):
  `notes/memory/feedback_explain_mechanism_first.md`,
  `feedback_chunk_decisions.md`, `feedback_no_question_tool_for_cli.md`,
  `feedback_draft_reasons_facts_only.md`,
  `feedback_settle_minor_questions.md`, `feedback_date_format.md`,
  `feedback_gated_approve_merge.md` and `user_review_strengths.md`.

## Decided

1. **ketchup's shape:** open with what waits on the person (or that
   nothing does); a short account of what happened, in plain words; then
   each call with its options, the pick, the evidence and the risk.
2. **Unlike ketchup, include copy-paste commands** for every step the
   person takes, each in its own code block. When an approval and a merge
   go together, give one line that merges only if the approval printed
   its success line (the gated line in `feedback_gated_approve_merge.md`).
   (Amended 2026-12-13, Mark's decision on jig #10: the success line is
   matched exactly, not as a substring, and with a merge judge the same
   line also checks the judge's revealed verdict on the current hand-off;
   see 6.)
3. **Reason text the person will sign** (for example an approval's
   `--reason`) states facts only: what was reviewed, what passed, on which
   commit. No inferred judgements.
4. **Before a design call:** explain how the thing works, then give the
   options inline (never in a question tool), and say whether the pick is
   the ideal or how things work today. One decision per message.
5. **Minor calls** the agent can settle are settled and reported in a line.
6. **Disagreements first:** where a reviewer or judge disagrees with the
   pick, say so before the person merges. The person catches policy and
   product problems; hidden technical defects are the agents' job.
   (Amended 2026-12-13, Mark's decision on jig #10, option C: a merge judge
   sealed until the person's call can't be reported before the approval,
   so the gated line checks it: after the approval succeeds, the line reads
   the revealed verdict on the current hand-off and merges only if it is
   MERGE; otherwise it stops before merging, says why, and the next message
   gives the judge's view.)
7. **Claims are evidence:** only what was observed, with failures reported
   as failures. Dates are written YYYY-MM-DD.

## With fid

Use fid's IDs for tasks, reviews, hand-offs and decisions, and give fid's
commands (`fid approve`, `fid epic approve`, `fid done <epic>`, `fid
accept`) with the person's actor and a facts-only reason.

## Leave out

Anything specific to one project, person's account names or emails.

## Done when

`SKILL.md` and `SOURCES.md` exist, and the PR shows one example report
for an invented state (one PR ready to approve and merge, one design call
waiting).
