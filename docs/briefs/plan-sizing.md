# Brief: plan-sizing (plan-work: shape slices by outcome)

`plan-work` asks for "small" slices and gives no way to tell whether one is.
Kauri's first real plan had 18 tasks and 87 criteria, and its larger code
tasks needed many more fix rounds than fid's. Mark agreed on 2026-12-27 that
the skill should shape slices by the independence of their outcomes, not by
lines of code.

## Evidence

From both projects' fid ledgers on 2026-12-27: high-risk code tasks reviewed
by GPT-6.3 Astra, with source lines counted at the first review.

| Source lines | Tasks | Failed reviews per task | Per 100 lines |
|---|---|---|---|
| Under 150 | 11 | 2.1 | 3.2 |
| 150-399 | 6 | 4.0 | 1.8 |
| 400 or more | 4 | 7.5 | 1.3 |

- Smaller tasks each finish in fewer rounds, but not for the code delivered.
  Each split also adds a build, a set of reviews and a merge.
- Lines miss small, hard work: fid tasks of 47, 73 and 96 lines failed 5, 4
  and 5 reviews.
- Counting criteria is no better. One criterion can hold several promises.
- Four Kauri tasks each wrote their own strict JSON reader, because no task
  owned the rule.
- fid's orchestrator and GPT-6.3 Astra reviewed the proposal separately. Both
  said to adopt it with changes: put named failures first, drop the numbers
  from the skill, and check where split parts join.

The samples are small. The outcome test rests on these examples and both
reviewers' judgement; it hasn't been measured.

## What to change

- **`plan-work` step 2:** the outcome test, one owner for shared rules, and
  named failures with their expected results.
- **`plan-work` step 3:** each slice is safe to merge by itself, a named task
  tests the joins, and the project's own size rules hold.
- **`plan-work` step 4:** how many PRs the person must merge, and why any
  unusually large slice stays whole.
- **`briefs.md`:** prompts for the same two things.
- **`orchestrate` step 2:** a cold read of the plan for riskier epics.

## Out of scope

- Line, file or criteria counts in the skill. A project may set its own.
- A rule to redesign after two failed reviews. Kauri is trying one;
  `orchestrate` step 4 already closes a whole kind of finding when it recurs.
- `build`, the reviewers, and fresh sessions for fixes.

## Done when

- `plan-work` reads correctly with its "With fid" section deleted, with and
  without a tracker, and stays readable in about a minute.
- The planner can apply each new rule without an estimate of lines.
- After about 10 more high-risk tasks, compare sessions per finished outcome,
  the person's merges and faults first found where slices join.
