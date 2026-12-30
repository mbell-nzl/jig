# Brief: orch-helper (jig v0.1.3)

An orchestrator session re-reads its whole conversation at every step, so
most of its cost is context. In fid it was cut by one read-only script that
answers "where does everything stand?", "is this PR ready?" and "tell me when
something needs me", and by a short hand-over file that lets a fresh session
start in minutes. Mark agreed on 2026-12-30 to move both into jig if they
worked through that day. They did. This is one PR, written by gpt-6.2-sol and
reviewed by GPT-6.3 Astra.

Read first:

- `notes/orch.py`, the script as fid runs it, with `notes/orch.json`;
- `notes/ORCHESTRATOR.md` and `notes/NOW.md`, fid's guide and hand-over;
- `skills/orchestrate/SKILL.md`, `orchestration-doc.md`, `sessions.md` and
  every script in `skills/orchestrate/scripts/`;
- `skills/catch-up/SKILL.md` (its With fid part) and `gated-line.md`;
- `tests/orchestrate_scripts_test.sh`, for its stubs and isolation.

`notes/` means
`/home/mark/.claude/projects/-home-mark-projects-fid/orchestration/`. Read
only the files named here. They hold fid's own paths and habits: take the
mechanism, not the details.

## What to build

### 1. `skills/orchestrate/scripts/fid-orch.py`

Python 3.9, standard library only, with `git`, `gh` and `fid`. It never
approves, merges, pushes, or writes to the ledger, and never prints or hints
at a judge's call before the person's own. Rewrite it for a reader: the
original is dense. Three commands:

- **`state`**: running loops with their last meaningful log line and its age,
  open PRs and why each isn't ready, main's CI and whether the main checkout
  matches it, what waits on the person, their last decisions, and machine
  resources. One screen at most.
- **`ready <pr>`**: every check before asking the person to merge, then the
  criteria and the PR's description. With `--reason` it also prints the full
  gated line and saves it; with `--epic-reason`, the plan re-approval that
  the merge makes necessary.
- **`watch [hours]`**: ends when a loop has ended and its PR's CI has
  settled, an approved PR has merged and main's CI is done, a decision needs
  acting on, or the machine is short of memory or disk. It keeps its place in
  a file, so a restart misses nothing.

Keep these behaviours, each of which fixed a real fault:

- fid counts checks against the `HEAD` of the worktree it runs in, so `ready`
  asks from a worktree at the PR's version and says so when there is none.
- `ready` refuses to write a command while anything is missing, refuses
  reasons that the shell could interpret, and names a plan approval that the
  merge would lapse.
- `watch` waits several readings before calling a loop ended, and reports
  that it can't read the ledger instead of staying silent.

Change these, which are wrong or fid-only in the original:

- **Required reviews** are guessed from the lane (two for Assured, one
  otherwise). Use the project's own policy: Routine work may need none, and a
  project can turn off the separate review. Find where fid reports it. If no
  fid command does, say so in the PR and show which source you used.
- **A project without a merge judge** must still be able to reach READY.
- **The default branch** is assumed to be `main`. Read it from `origin/HEAD`.
- **Ledger reads** open the database file through `sqlite3`. Use `fid sql`,
  as jig's other scripts do.
- **Files** go in the project's `.orchestration/`, never beside the script,
  because an installed skill folder is replaced on update. Optional settings
  go in `.orchestration/orch.json`: the person's name, tasks to leave out,
  and the warning levels for memory and for each disk path to watch. Nothing
  about Windows drives or fid's own helper scripts is built in. The loop
  driver to recognise is `fid-loop.sh`.

### 2. Hand-over between sessions

- A new `skills/orchestrate/handover.md` with a template for
  `.orchestration/now.md`: next step, work in flight, order of work, what is
  owed and when, open ideas; under 40 lines, rewritten at each hand-over,
  never appended to. It says when to hand over (at a break between
  hand-offs, at about 100k tokens of context) and gives the one line the
  person pastes into the fresh session.
- `SKILL.md`'s Pick up reads that file, runs `state`, and starts `watch`.
  Where the file and `state` differ, `state` wins.
- Standing how-tos the orchestrator learns about the project or machine go
  in `.orchestration/guide.md`. Delegations and other rules that are the
  person's to set stay in `docs/orchestration.md`, which only their merge
  changes. Say this once.
- Keep `SKILL.md` no longer than it is now: move or cut what the script and
  `handover.md` replace.

### 3. Delegated answers

An orchestrator answering a builder's question now does it under its own
name: `fid answer --actor agent:orchestrator -- <task> '<answer>'`. Correct
`orchestrate` (Delegation and With fid), which still says to use the person's
actor and a prefix. The person's own answer keeps `human:<name>`. Delegated
merges keep their prefix, because the comment is posted from the person's
GitHub account.

### 4. Overlapping scripts

`watch` and `state` overlap `after-merge.sh`, `fid-loop.sh` and
`fid-approval.py`. For each script in `skills/orchestrate/scripts/`, say in
the PR whether it stays, shrinks or goes, and why. Remove only what the new
script fully replaces, together with its tests and every mention. Keep
whatever delegated merges need, and the clean fast-forward to a commit whose
CI passed. A running kauri loop was started by `fid-loop.sh`, so its
arguments and behaviour stay as they are.

## Tests

Put them in a new `tests/fid_orch_test.py`, with stub `gh` and `fid`, a
scratch repository and no network, so it can run beside the existing suite.
Keep polling times settable so the file finishes in under a minute. Cover:

1. `ready` says READY only when each condition holds; one failing case per
   condition, including Routine with no review required, the separate review
   turned off, and no judge configured;
2. no output of any command contains the judge's call while it is sealed;
3. the written command is valid shell, and stops when the approval fails, the
   hand-off has moved or the judge says HOLD;
4. `watch` ends for each of its reasons, not for a loop that restarts within
   its grace period, and misses nothing across a restart;
5. no command changes the ledger, the repository or GitHub.

Existing tests stay unless the script they test goes.

## Out of scope

Pausing and restarting loops, installing a new fid build, and any change to
`loops/`.

## Done when

The three commands work as above in a project other than fid, a fresh
session can pick up from `now.md` and `state` alone, delegated answers name
the orchestrator, no two scripts do the same job, and every test passes.
