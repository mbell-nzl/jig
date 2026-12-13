# Brief: the default loop, moved from fid (slice 5)

Written by gpt-6.1-sol in a fresh session, after `build` has merged;
reviewed by GPT-6.3 Astra and a fresh Claude Opus 5.5 session with
`review-code` and `review-test-adequacy`. Follow `AGENTS.md`, including
"Code in jig".

## Job

Copy fid's loop into jig's `loops/` as the kit's default loop, and make it
work for any project that uses fid. fid keeps its own copy (D2: the first
loop was written in fid's repo, then promoted to the kit). fid owns the
loop contract; the loop checks it at startup.

## Read first

In `/home/mark/projects/fid`: `loops/README.md`, `loops/loop.py`,
`loops/prompts/`, `loops/selftest.py`, `loops/selftest_stubs.py`,
`loops/selftest_leftovers.py`, `loops/selftest.sh`,
`docs/specs/LOOP_CONTRACT.md`, and D2 in
`docs/reset/2026-10-31-reset-decisions.md`. In this repo: the merged
`build` skill.

## Decided

1. **Copy** `loop.py`, `prompts/`, the self-test files and the README into
   `loops/`. Not fid's Go test files, which test fid's own policy.
2. **Remove fid's repo from the defaults:** `LOOP_GH_REPO` comes from the
   project (for example `gh repo view --json nameWithOwner`) or must be
   set; `LOOP_BACKLOG_EPIC` has no default and the loop stops with a clear
   message when it's unset and a builder reports left-over work.
3. **Shorten the builder prompt** so the habits the `build` skill now holds
   point to the skill instead (the `build` PR lists those lines). The
   prompt keeps the loop's own mechanics: the hold, the check command, the
   answers file, parking, the report path and "Left over". Project-specific
   test commands (fid's Go packages) move out: the project's AGENTS.md
   names them.
4. **The reviewer prompt** names the jig reviewer and its profiles as
   installed in the project.
5. **Behaviour is otherwise unchanged.** The self-test proves it: it runs
   standalone with `python3` and `sh`, without Go.
6. **The README** says what the loop needs (fid, git, gh, the agent CLIs),
   the settings it reads, and that fid's `LOOP_CONTRACT.md` defines the
   contract.

## Leave out

Per-stream reviewer models (one reviewer command still serves both review
streams); any change to fid's own copy; new loop features.

## Done when

`loops/` exists with the generalised loop, prompts, README and self-test;
the self-test passes in jig; and the PR lists each difference from fid's
copy with its reason.
