# Brief: the consistency pass before the release (slice 6 prep)

Written by gpt-6.1-sol in a fresh session.
- **Round 1:** GPT-6.3 Astra and a fresh Claude Opus 5.5 session review
  it, with `review-skill` for the skill edits and `review-code` for the
  rest. This follows Mark's decision of 2026-12-15: Opus reviews round 1
  of PRs Codex wrote.
- **Later rounds:** Astra and gpt-6.1-sol.

Follow `AGENTS.md`. The orchestrator wrote this brief; it is added to
`docs/briefs/` in this item's PR.

## Job

One small PR that makes the merged kit agree with itself before v0.1.0 is
tagged. It resolves the overlaps reviews found after each item merged, and
records two process decisions Mark made during the build. It adds no new
behaviour.

## Read first

- `AGENTS.md`, `README.md` and `docs/plan/v0.1.0.md`.
- Every `skills/*/SKILL.md`, and the files each one points to.
- `skills/catch-up/design-call.md`, `skills/grill/SKILL.md`,
  `skills/orchestrate/SKILL.md` and `skills/orchestrate/sessions.md`.

## Decided

1. **`grill` points to `catch-up` for the design-call format** (jig #10,
   "Left over").
   - **Point:** where `grill` describes how to put a decision to the person
     (explain how it works first; options with what each gets and costs;
     the pick marked as ideal or today's behaviour; the question on its
     own line), it points to `../catch-up/design-call.md` instead.
   - **Keep:** its interview-specific rules (one question at a time, and
     so on).
2. **Record Mark's review decision of 2026-12-15 (option A).**
   - **The decision:** reviews are by GPT-6.3 Astra and gpt-6.1-sol. A
     fresh Claude Opus 5.5 session also reviews round 1 of a PR Codex
     wrote, as the one non-OpenAI view. The reason was Claude's 5-hour
     usage window.
   - **Where it goes:**
     - `AGENTS.md`, "How work runs here", step 5;
     - the plan's "Review of every item" section, as a dated amendment
       that leaves the original text readable.
   - **The plan's authorship line:** add a dated note that `retro` was
     written by gpt-6.1-sol, and that `orchestrate`'s later fix rounds
     were by gpt-6.1-sol.
3. **Record when another review round runs.** The plan says a second
   round runs "only where a fix changed what the item tells an agent to
   do". The practice was: another round when a major finding was raised;
   otherwise the orchestrator checks the fix against the list. This is
   `orchestrate`'s step 4.
   - **`AGENTS.md`:** step 5 points to `orchestrate`'s step 4 instead of
     restating it.
   - **The plan:** add a dated note.
4. **Two prompts for the reviewer** (jig #18, "Left over").
   - **Where they are:**
     - README's "Running a review" holds the prompt for reviewing jig's
       own PRs from a jig checkout;
     - `orchestrate`'s `sessions.md` holds the prompt for an installed
       project.
   - **What to do:** make each say which case it covers and point to the
       other. Don't merge them.
5. **Every link between kit files resolves.** Check every relative link
   and `../<name>/SKILL.md` pointer in `skills/`, `agents/`, `loops/`,
   `README.md` and `AGENTS.md`, and fix any that don't. jig #7 and #12
   flagged links to sibling items that hadn't merged yet. List each link
   checked and how in the PR.
6. **The README matches the kit.** It lists eleven skills, the reviewer
   with its three profiles, and the loop. Check each line against the
   skill's own description, and fix any that disagree.

## Leave out

Anything that changes what a skill tells an agent to do, beyond the
pointers above. Any finding outside these six items goes under "Left over"
in the PR, for after the release.

## Done when

The PR does items 1 to 6. It lists every link it checked. `sh
loops/selftest.sh`, `python3 tests/install_test.py` and `sh
tests/orchestrate_scripts_test.sh` pass, unchanged.
