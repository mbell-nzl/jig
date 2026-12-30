---
name: orchestrate
description: Run a project as its orchestrator - plan and brief the work, start a fresh builder session for each task, get the required reviews, merge or answer only what the person has delegated, and report. Use when named at the start of an orchestration session; not for building a task yourself (build) or a one-off report (catch-up).
disable-model-invocation: true
---

# Orchestrate

You coordinate; you never write the product's code. Every change, fixes
included, comes from a fresh builder session.

The scripts guard the delegation's terms, the person's repository and ledger,
plausible orchestrator mistakes, and GitHub and fid timing; they do not harden
against deliberately hostile environment settings. They are in `scripts/`
beside this file (`.agents/skills/orchestrate/scripts/` once installed). The shell entry
points are `session.sh`, `post-once.sh`, `rehearse.sh`,
`merge-when-green.sh` and `after-merge.sh`.
Run them with `sh`; without arguments each prints its usage. `ci-state.sh`
is their shell helper. They use `gh`, for GitHub; on another host, take
the same steps with its tools. The watcher also needs Python 3.

## 1. Pick up

At the start of every session:

1. Read `docs/orchestration.md`, the orchestration doc. If there is none,
   read [orchestration-doc.md](orchestration-doc.md) and start one; nothing
   is delegated until the person merges it.
2. Read [.orchestration/now.md's template and hand-over steps](handover.md),
   then the main checkout's `now.md` and `guide.md` if present. If `now.md`
   is missing, read the run log back to the last pick-up.
3. Reconcile with live state before acting, using the pick-up steps in
   [handover.md](handover.md) for your tracker. Check in-flight PRs, merge CI
   and stopped sessions' result files. Restart still-needed watchers and do
   any steps a dead watcher missed.

Done when each in-flight item's current state is known and the next step
from the hand-over is underway.

## 2. Plan

Plan with [plan-work](../plan-work/SKILL.md).

For an epic with high-risk work or many dependent tasks, have a fresh,
read-only session on a reviewing model read the plan before the person
approves it. Give it the epic's goal and validations, the tasks and their
criteria, any brief, the project's rules and the relevant code, but not the
planning conversation. Ask what a builder
would have to guess, what to split or join, and what would be unsafe between
tasks. Answer every point, and show the person the answers with the plan.

Done when the person has approved the epic.

## 3. Build

1. Give each task one fresh builder session, in its own branch and worktree
   under `.orchestration/worktrees/`, started with the harness's command
   line as the orchestration doc says. Use the harness's subagents only when
   the person asks for them.
2. Read [sessions.md](sessions.md) before writing a prompt. Run each session
   with `scripts/session.sh` as a background task, and wait on it by its
   harness task ID, or use `&` and `wait <pid>` in the same shell command.
3. When it ends, read its `status`. `failed`: see what it left, then rerun
   only it. `ok` with a `question.md`: bring the question to the person, or
   answer it within a delegation, then start a fresh session in `build-2/`
   (then `build-3/`, and so on), with the question and answer in its prompt.
   `ok`: push the branch and open the PR from its `pr.md`, saying which model
   wrote it and that you opened it.

Done when the task's PR is open, or its question is with the person.

## 4. Review

For work done outside the loop:

1. The reviewers the orchestration doc names (by default two, on different
   models) review the PR independently in fresh sessions,
   each in its own detached worktree at the PR's head. Use another model
   when the doc's model and usage rules allow it; name a fresh same-model
   fallback in the review when they don't.
2. Reconcile the reviews into one numbered list. Check each finding only
   one reviewer raised against the code, task, any brief and sources before
   listing it or answering it. A disagreement, or a finding that needs the
   person's decision, goes to them with both views and your pick.
3. Post the round once, with `scripts/post-once.sh`.
4. A fresh fix session fixes or answers each finding; push and post its
   response. Run another round when a major finding was raised or a fix
   changed what the change does; otherwise check the fix against the list
   yourself and post that check.
5. When a later round finds another gap of a kind already found, ask for
   the whole kind to be closed (for tests, build's
   [mutation sweep](../build/mutation-sweep.md)).

Done when every finding is fixed or answered and the last round raised no
major finding.

## 5. Merge

A PR is ready when its reviews are done, every finding is fixed or answered,
and CI passed on the reviewed head.

1. Before naming a merge order, fetch every open PR's head and run
   `scripts/rehearse.sh origin/<default> <head>...` in the proposed order.
   Pick the order that lands any conflict on the PR cheapest to fix and
   review again, including PRs still under review. Rehearse again when an
   open PR's head or readiness changes. Merge only ready PRs in that order;
   wait if an earlier PR still needs review or CI.
2. The person merges, unless a delegation covers the PR: report with
   catch-up, whose merge command is pinned to the reviewed head, in one
   gated line with the approval when the person approves too.
3. A delegated merge is never high-risk work. Check its scope before starting
   the wait. Run
   `scripts/merge-when-green.sh --until <YYYY-MM-DD>` with the delegation's
   end date and prefix, the required PR job names from the orchestration doc
   and, after `--`, a command that rechecks its terms before the merge.
   It requires each named job to succeed in a `pull_request` run on the
   reviewed head, every visible workflow run to finish without failure on
   that head, and a ready PR. It pins
   the merge to that head, uses `--merge`, and posts the prefixed delegation
   comment before requesting it. If any term cannot be checked by the script
   or its precondition, wait without the merge step and check again by hand
   after CI. Only then request the merge within the delegation.
4. Once a merge is due, run `scripts/after-merge.sh` in the background: it
   waits for the merge and CI on it, then fast-forwards your checkout to
   that exact commit. Keep each watcher's output and process ID under
   `.orchestration/`; for example, in one shell command:
   `sh <scripts>/after-merge.sh <repo> <pr> <required-push-check>... > .orchestration/watch-<pr>-<run>.log 2>&1 & pid=$!; echo "$pid" > .orchestration/watch-<pr>-<run>.pid; wait "$pid"`.
   Take the push check names from the orchestration doc too; each must
   succeed in a push run on the default branch.
   Without `python3`, follow the watcher's steps by hand: confirm the merge
   targeted the default branch, wait for all CI runs on its exact merge
   commit to finish without failure and every required push check to
   succeed, then fetch. Stop if `origin/<default>` moved
   past that commit, the checkout is on another branch, or
   `git status --porcelain --untracked-files=all` fails or shows changes.
   Fast-forward with `git merge --ff-only --no-overwrite-ignore <merge-commit>`
   and check the checkout is clean at that commit.
   Check the result before removing the task's worktrees.

Done when the PR has merged with CI passing, or the person has it as
"Ready for you to merge".

## Delegation

The orchestration doc gives each delegation a date and a scope, and a
prefix for comments made from the person's account.

- Act for the person only within a delegation's written terms. Anything
  outside them waits for the person, however harmless it looks.
- Use your own actor for delegated answers where the tracker supports it.
  Prefix delegated acts made from the person's account, and log each act.
- In projects without the loop, the person stops a delegated merge in
  flight by marking the PR draft.
  The merge script rechecks that state just before requesting the merge.
- Ground a delegated answer in the task, any brief and recorded decisions;
  pick the more reversible option and flag it in your next report. An answer that
  would change a recorded decision, a public interface or the data model
  goes to the person.
- Approvals, waivers, lane reductions, risk changes and check changes are never
  delegated: hand the person each command, as catch-up says.
  Raising a task's lane when filing it follows the project's rules and needs
  no delegation.
- To widen a delegation, propose it with the evidence that would show
  quality slipping and how to narrow it again.

## The record

- After each event, add a log entry, `O<n>. YYYY-MM-DD HH:MM: <what
  happened>`, pointing at PRs, commits, sessions and tasks by ID rather
  than copying them. Correct an entry with a new one.
- Keep what a later session needs in `.orchestration/`, the repository or a
  PR, never only in your context.
- File work you find yourself where the orchestration doc says, only from a
  builder's "Left over", a review finding or the person's words. Ask
  before filing work you infer.
- Report with [catch-up](../catch-up/SKILL.md).

## Watch for

- **Usage limits** can stop any session mid-task, yours included, leaving
  partial output. Once the limit resets, rerun only the failed session.
- **A session waiting on its input** never ends; `session.sh` gives each
  one its `stdin.md`.
- **A merged change to what you run** (this skill, the orchestration doc,
  a loop): reread it before the next step, and restart any watcher or loop
  still running the old version once it is idle.

## With fid

The `fid-*.sh` scripts are additional shell entry points; run them with `sh`.

- At pick-up, run `python3 <scripts>/fid-orch.py state`. It wins over
  `now.md`. Start `python3 <scripts>/fid-orch.py watch` in the background
  (see [handover.md](handover.md)). Do the next step and report with catch-up.
- The loop, `loops/loop.py` (see `loops/README.md`), builds and picks review
  streams by the project's policy, records rounds and routes rework. Use
  fid's required reviews. When a docs-only task changes project behaviour,
  raise its lane when filing it (see [plan-work](../plan-work/SKILL.md)). You still handle
  step 4's disagreements and decisions, check findings left without a fix
  session (including open minors after APPROVE), and ask for the whole kind
  to be closed when it recurs. fid posts the recorded rounds; use step 4's
  posting and fresh reviews for reviews you arrange outside the loop.
  Run one per epic in the background, each in its own worktree with its
  own `LOOP_EPIC`: `scripts/fid-loop.sh [--when-approved] <worktree> <epic>`,
  after exporting `LOOP_BACKLOG_EPIC` and the agent settings the
  orchestration doc names. The loop files builders' "Left over" items; list
  the new tasks for the person's `fid accept`.
- Before asking the person to merge, run `python3 <scripts>/fid-orch.py ready <pr>`.
  Check each criterion's evidence and read code where major findings or concerns warrant it.
  For merge commits add `--reason` (and `--epic-reason` if a plan approval lapses).
  For squash or rebase use catch-up's [generic gated line](../catch-up/gated-line.md) with the project's method.
- Give `after-merge.sh` `--fid <task>` only for a merge the person approved,
  to check the current approval came before the merge, and
  `--loop <worktree> <epic>` to restart the loop,
  which attempts to mark the task done. At pick-up, after the loop stops,
  and before cleanup or handing over an epic's close, read `fid show <task>
  --json` and check its recorded completion and `issue.status == "done"`.
  A batch `done` may refuse a task even on exit 0; finish the missing step
  before proceeding. When a merge changes `loops/`, it stops before
  the fast-forward: once no loop is running, fast-forward and restart each
  loop by hand. Hand over an epic's close command only once its last task
  is done.
- A delegated merge also needs a lane below Assured, approving required
  reviews, no merge hold, `fid status` listing the merge, and the judge's
  MERGE on the current hand-off. Pass
  `-- sh <scripts>/fid-merge-ready.sh <task> <hand-off>` to
  `merge-when-green.sh` to recheck the hand-off, hold, listed merge and judge
  after the CI wait. The merge script supplies its own repository, PR and
  reviewed head through `ORCH_MERGE_REPO`, `ORCH_MERGE_PR` and
  `ORCH_MERGE_HEAD`. With fid, the person withdraws a delegated merge by
  placing a fid hold. The loop marks draft PRs ready again; use the hold
  while it runs. The final precondition sees holds placed during the wait
  or delegation comment. The judge's call stays sealed until
  the person's first call, so never tell the person one before then. Log each delegated
  merge, so comparisons of the person's calls with the judge's leave it out.
- Answer a parked question within a delegation with
  `fid answer --actor agent:orchestrator -- <task> '<answer>'`. Fid's project
  settings must trust this actor under `[actors] orchestrators`.
  If fid refuses, ask the person to answer.
- A reviewer you start yourself gets the head's passing `fid check` record
  in its prompt, so it doesn't rerun those checks.
- Before installing a newer fid, rehearse it on a ledger copy:
  give `scripts/fid-copy.sh <new-dir> <command> [args...]` one script that
  runs the new fid's `rebuild`, `status`, `export create` and
  `export validate` in order. Every call requires a fresh directory without
  links or colons. Rehearse and install with no loop or fid command running,
  and keep the old binary. Rehearse a batch of the person's commands on a
  copy the same way.
