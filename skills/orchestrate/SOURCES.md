# orchestrate: sources

## Sources

| # | Source | Commit | Licence |
|---|---|---|---|
| 1 | The orchestrator's notes (`notes/` in the brief): every file in `notes/memory/`; the run log `notes/orchestration/decisions-so-far.md`, entries O560 to O650, and earlier entries searched for a rule's reason (item 119, O417, O423, O424, O459); and the scripts `loop-run.sh`, `await-merge-and-continue.sh`, `merge-and-continue.sh`, `start-on-approval.sh`, `repin.sh`, `file-pretrial-epics.sh`, `jig-orch.py`, `jig-post.sh`, `jig-author-prompt.md` and `jig-fix-prompt.md` | not versioned; read 2026-12-14 | Mark's own notes, unpublished; nothing copied beyond the command forms below, which were rewritten |
| 2 | fid: `docs/reset/2026-12-13-jig-skills-review.md` (decision 6 and revision 1); `docs/specs/04_TRD_CONFIG.md` (the ledger at `<git-common-dir>/fid/`, `write.lock`, the user config and backup target under `XDG_CONFIG_HOME`); `docs/specs/03_TRD_SCHEMA.md` (`person_decisions` and its kinds); the `review_rounds` table and `fid sql`'s output, read from the installed build; `loops/README.md`, background only; `internal/show/`, `internal/epicplan/record.go` and `internal/status/approval.go` (current approval views and merge eligibility, checked again 2026-12-15) | `226f8f495b818038d9528c1e3423fde2f4fb74e0`; installed fid revision `7173ff27d582` | MIT, Mark Bell |
| 3 | jig: `AGENTS.md`, `docs/plan/v0.1.0.md`, `docs/briefs/orchestrate.md` and the orchestrator's addendum to it; `skills/catch-up/`, `skills/plan-work/`, `skills/build/`; `agents/reviewer/AGENT.md` (the reviewer's inputs and its `## Review: APPROVE \| CHANGES` first line); `loops/README.md` and `loops/prompts/reviewer.md` (the installed reviewer's paths) | `1ae4909c5c81b4c24e8447b1be0a947b7bc4c509` | MIT (jig's root `LICENSE`) |
| 4 | `mattpocock/skills`: `skills/in-progress/chief-of-staff/SKILL.md` and `skills/in-progress/software-factory/SKILL.md` | `8497ce434abe59d36dc159ef47d46b4f84912c4f` | MIT, Matt Pocock; notice below |
| 5 | pstack (Lauren Tan, in `cursor/plugins`): `pstack/skills/show-me-your-work/SKILL.md` | `c6a1d764ee9eb0308ee099e17c04e566c76128b9` | MIT, Lauren Tan (`pstack/LICENSE`); notice below |
| 6 | `obra/superpowers`: `skills/subagent-driven-development/SKILL.md` and its `references/` (`resuming.md`, `fix-loop.md`, `handling-reports.md`) | `522986dabe61efd8bee711a6ffe30df679cf6195` | MIT, Jesse Vincent; notice below |
| 7 | jig: `README.md` and `docs/briefs/consistency.md` | `dab44bcacac37eb0083b43a16b041c1969c3c426` | MIT (jig's root `LICENSE`) |
| 8 | jig: `docs/briefs/kauri-fixes.md`, recording kauri's Phase 0R report and Mark's decisions of 2026-12-18 | `eed61de1c8c48f850e3dd8df839f936535a8f621` | MIT; jig's root `LICENSE` |
| 9 | fid: `docs/reset/2026-10-31-reset-decisions.md`, Work model and item 8 of What `done` requires | `b9d41d8963af28724a5c1cd00a3ca214e67b4502` | MIT; fid's root `LICENSE` |
| 10 | jig: `docs/briefs/plan-sizing.md`, the brief for step 2's plan read, and Mark's decision of 2026-12-27 | `9f879c5ad46319c1c9ab1a6266d972d6ff8d6f14` | MIT; jig's root `LICENSE` |
| 11 | fid's orchestrator's `notes/orch.py`, `notes/orch.json`, `notes/ORCHESTRATOR.md` and `notes/NOW.md` (paths as in `docs/briefs/orch-helper.md`) | not versioned; read 2026-12-31 | Mark's own notes, unpublished |
| 12 | fid: `internal/mergeready/readiness.go`, `read.go`, `internal/show/merge_readiness.go`, `show.go`, `check_state.go`, `internal/next/next.go`, `internal/journal/rework.go`, `internal/holdwork/allowance.go`, `internal/holds/holds.go`, `internal/reviewrecord/admission.go`, `judge.go`, `judge_currency.go`, `cmd/fid/sql.go`, `policy_test.go`, `internal/epicplan/record.go`, `snapshot.go`, `documents.go`, `migrations/0046_baseline.up.sql`, `0052_delegated_answers.up.sql`, `docs/specs/04_TRD_CONFIG.md`, `06_DESIGN_PLAN_CLI.md`, `LOOP_CONTRACT.md`, `loops/README.md` | `1a7c47069feafa31efe1753205097cb7cdb989d4` (also checked `mergeready/readiness.go` at `076b1dc3`, installed revision in source 11) | MIT; fid's root `LICENSE` |
| 13 | jig: `docs/briefs/orch-helper.md`, `skills/orchestrate/`, `skills/catch-up/`, `tests/orchestrate_scripts_test.sh` | `ae13f680e125e02e21ec8a3657a049ca8f59d0f9` | MIT; jig's root `LICENSE` |

Sources 4 to 6 are the documented checkouts under
`/home/mark/projects/external`, and fid is at `/home/mark/projects/fid`;
all were clean at the commits above when read on 2026-12-14. `gh` flags and
JSON fields were checked against `gh` 2.92.0's help and a merged fid PR;
`git merge-tree --write-tree` against git 2.56.1.

Round 2 also uses source 2's
`cmd/fid/testdata/approval-display/current-show.json` (`issue.show`, same
commit and MIT licence) for `tests/fixtures/orchestrate/fid-show.json`.
Only the task ID, current issue lane, hand-off ID, PR URL and head were
changed to the scratch test's identities. The hand-off keeps fid's shape,
with no invented `handoff.lane`; the gate reads `issue.lane`.

## What was taken, changed and why

Read sources 8 and 9 on 2026-12-18; the cited fid file was clean. For
v0.1.1, source 8 supersedes the blanket review and lane-change wording
below: fid schedules Routine's test-adequacy review only when tests change,
Standard's code review and Assured's separate review. Step 4's fresh reviews
are for work outside the loop; its reconciliation still applies to loop
findings. The description now asks for required reviews. Docs-only tasks
that change project behaviour get a higher lane at filing, via plan-work;
only lane reductions remain reserved to the person. This follows Mark's
decision instead of arranging extra reviews by hand.

Fix round 1, from Astra's reconciled review supplied on 2026-12-18:
the orchestration-doc template and delegation guard now agree that a
filing-time lane raise follows the project's rules without a person's
delegation. Lane reductions, risk changes, approvals, waivers and check
changes remain with the person.

| Part | From | Taken and changed |
|---|---|---|
| The job and the rules | 2 (decision 6, revision 1), 3 (the brief) | The orchestrator plans, briefs, routes work and reports, and never writes product code; one fresh builder per task; review on another model when there is one; the person approves epics and high-risk merges; merges and answers only under a stated delegation; approvals, waivers, lane and check changes never delegated; subagents only when asked; reports through catch-up. |
| Steps 3 and 4: build, review, fix | 1 (`jig-orch.py`, `jig-post.sh`, the jig run from O618), 6 | A fresh author session per item, the orchestration doc's reviewers (by default two on different models), in fresh detached worktrees; a same-model fallback is named in the prompt, one reconciled list, fix rounds, another round only after a major finding or a fix that changes behaviour, and otherwise the orchestrator checks the fix (O626, O627). Kept from superpowers: the controller never fixes findings itself, and doesn't pre-judge them for the reviewer. Changed from superpowers: separate harness sessions rather than subagents (Mark's rule: subagents only when he asks); builders may run side by side in separate worktrees; no "continuous execution" or "rulings, not stalls", because here a session acts only within the person's written delegations and brings every other call to them. "Close the whole kind" comes from the mutation-sweep note (two single-gap rounds in a row) and the differential-test history in the same note. |
| Reviewer prompt location (2026-12-15) | 7 | Labelled `sessions.md`'s prompt for installed projects and pointed to the README for jig's own PRs, keeping the two prompts separate as the consistency brief decides. The README link names jig on GitHub so it still points to jig after installation. |
| Step 1: pick up and reconcile | 1 (`feedback_watchers_die_with_session.md`, O574, O577, O639), 6 (`resuming.md`) | Watchers die with the session, so reconcile before acting and restart only what is still needed. superpowers resumes from its ledger and never re-dispatches finished tasks; here the run log and each session's `status` file play that part. |
| The orchestration doc, `orchestration-doc.md` | 2 (decision 6), 4 (chief-of-staff: agree a location before the first write) | Standing rules in one doc in the project repo, changed only through a PR the person merges; nothing is delegated until the first one merges. Its sections hold what the notes held per person: delegations with date, scope and prefix (the prefix wording follows `feedback_delegated_loop_answers.md`), session commands and limits, reporting additions, project facts. |
| The run log and the record | 1 (`decisions-so-far.md`'s numbered, dated entries; `reference_durable_orchestration_notes.md`), 4 (chief-of-staff: write history, date every claim, supersede), 5 (append-only, evidence as a pointer) | Entries `O<n>. YYYY-MM-DD HH:MM:`, pointing at IDs, corrected by a new entry, in `.orchestration/` (decision 6). Not taken: show-me-your-work's TSV, transcript audit and cross-model review of the trail, since every PR is already reviewed on two models and the log is the orchestrator's own working record. |
| Delegation | 1 (`feedback_delegated_loop_answers.md`, item 119, O417, O423, O424, O437, O459, O587, O588), 2, 4 (software-factory: start slow, brakes before accelerators; chief-of-staff: changes to the setup start as offers), `user_factory_not_slop.md` | Act only within the written terms (O459: a judge HOLD for a missing PR wasn't merged, though the reason looked harmless); prefix and log every act; ground answers in the brief and decisions, prefer the reversible option and flag it; leave anything that changes a public interface or a recorded decision to the person (O437). Widening a delegation is a proposal with the evidence that would show quality slipping and how to narrow it again. |
| `session.sh` | 1 (`jig-orch.py`'s `review.md` only for a real `## Review` result, its `JIG_ONLY` rerun; O629, O632, O634, O642; `feedback_cross_model_reviews.md`'s hang on stdin) | Generalised to any session and result file: a session counts only if it exits 0 and its result starts with the expected line, and a rerun skips a session already `ok`. Added: it keeps a failed attempt's files (O629 saved a partial draft by hand), and won't start without `stdin.md`, so no session waits on its input. Waiting in the same shell command, or by harness task ID, replaces `pgrep -f` (O629). An answered question gets `build-2/`, then `build-3/`, with the question and answer in the new prompt, so an earlier `ok` session cannot skip it. |
| `post-once.sh` | 1 (`jig-post.sh`; O635, O648) | Rerunning the posting script made duplicate comments twice; the script records each posted file and checks PR comments for a stable hidden marker before posting, so a lost response can be retried without duplication; a failed local record write returns failure. |
| `rehearse.sh` | 1 (`feedback_merge_order.md`; O560, O561) | The note's `git merge-tree` of each later PR against the earlier ones, chained with `git commit-tree` so it needs no scratch worktree and changes no branch. A conflicting head is left out, so one run shows who absorbs which conflict in a given order. |
| `merge-when-green.sh` | 1 (`merge-and-continue.sh`) | Kept: merge only if the head is still the reviewed one and every check finished without failing, pinned with `--match-head-commit`. Changed: the repository is an argument; delegated merges use only `--merge`, with the delegation's prefix in the merge commit and a comment posted before requesting it. It fails closed on unknown check states and empty checks, waits for every head workflow run to finish, and requires each configured job in a `pull_request` run on that head. `--until` checks the delegation's inclusive local end date before and after the wait and just before merging. The precondition receives this merge's repository, PR and head through the environment. `ci-state.sh` classifies raw fields in shell; the stub also checks each gh extraction expression. Only a confirmed MERGED state with a merge commit is announced as merged. The steps after the merge moved to `after-merge.sh`. |
| `after-merge.sh` | 1 (`await-merge-and-continue.sh`, the second half of `merge-and-continue.sh`; O599, O562 to O565) | Kept: wait for the merge, check the approval came first, wait for CI on the merge commit, fast-forward, restart the loop, and stop before the fast-forward when the loop changed. Changed: no repository, path or ID is built in; the approval is read from `fid show --json` and counts only when current, using `fid-approval.py`; all merge-commit runs must finish with at least one success; it fast-forwards only a clean checkout on the base branch to that exact commit, stopping if the branch moved on; a failed fast-forward prevents restart; it watches all of `loops/`, where the original watched `loops/prompts/` and `loops/loop.py`, because jig's loop also reads `contract.json`. The fid steps run only with `--fid` and `--loop`. |
| `fid-loop.sh` | 1 (`loop-run.sh`, `start-on-approval.sh`), 3 (`loops/README.md`) | Kept: one build worktree and `LOOP_EPIC` per loop, a fetch first (the loop never fetches), the log per run, and waiting for the epic's approval before starting. Changed: runs the project's `loops/loop.py`; `LOOP_GH_REPO` comes from `gh repo view` as jig's loop README says; the approval is read from `fid show --json` and must be current for the requested epic. Existing paths must be registered worktree roots of the same repository, other than the main checkout. `--at` rechecks the CI-verified commit after the wrapper's own fetch before a restart. Dropped: fid's checkout path and default epic, its Go cache directories (fid-specific; `loops/README.md` covers extra `--add-dir` roots), the agent commands (the loop's defaults or the orchestration doc), and the HTTPS push rewrite (a fact about one machine, for the orchestration doc). |
| `fid-merge-ready.sh` | 2 (`internal/show/`, `internal/status/approval.go`), round 1 finding 2 | Rechecks the hand-off, lane, hold and listed merge with current fid reads, then runs `fid-judge.sh`; passed as the merge command's precondition so a hold placed during the CI wait stops it. |
| `fid-judge.sh` | 1 (O417: "the judge's sealed call is MERGE, read raw (fid sql)"; `merge-and-continue.sh`'s preconditions), 2 (`review_rounds`) | The delegated merge's judge check as a gate that passes only on MERGE. Added: it never runs for a merge the person decides, and the person is never told a sealed call before their own, because sealing keeps their call independent (`user_review_strengths.md`). |
| `fid-copy.sh` | 1 (`repin.sh`; O573, O578, O592), 2 (`04_TRD_CONFIG.md`) | Kept: refuse while `write.lock` exists, copy the ledger into a clone, isolate `XDG_CONFIG_HOME` so no backup reaches the real target. Changed: every call requires a fresh path with no links; it runs one command or script, so one isolated copy rehearses a new fid, a batch of the person's commands (O578) or a read. Existing and interrupted copies are refused, and isolation is checked before the command runs. Added: `gh` refuses and pushes are disabled in the copy, because commands such as `fid approve` post to GitHub (O633), and the copy's `origin/*` matches the checkout's. Dropped: building fid from source, fid's own re-pin step (the brief leaves it out). |
| Dropped: `file-pretrial-epics.sh` | 1 | Filing epics and tasks with `fid issue create` and retry keys belongs to plan-work's With fid (one home per rule). |
| With fid | 1, 2, 3 | Each line generalises a script or note above; catch-up keeps the person's commands and the `fid answer` line, and jig's `loops/README.md` keeps the loop's own rules. |

For v0.1.3, sources 11–13 supersede the earlier pick-up and delegated-answer
wording. `fid-orch.py` generalises the live report, gated line and persistent
watcher. It reads the project's default branch and asks fid from a worktree
at the PR head. `fid show --json` already reports `reviews-not-approved` in
`merge_readiness.missing`, computed by fid from the frozen lane, profiles,
policy and review currency. The helper selects that reason and other
independent gates, leaving the judge-dependent fields out of reports. It
uses `fid sql` for ledger rows and never reads a judge record's payload
from SQL. `judge: false` in the local helper settings covers projects without
a judge. Fid's policy has no such switch. A recorded current judge is still
gated. The helper uses an atomic watch file and the ledger's row order to
preserve decisions across restarts. The old merge and loop drivers remain
for their distinct actions and their stricter merge/restart preconditions.
`handover.md` takes the next-step, in-flight work, order, owed and ideas
sections from NOW.md. The project's own guide and local settings stay in
`.orchestration/`. Delegated answers now use `agent:orchestrator` and merges
from the person's GitHub account retain their prefix. Round 1 of jig #29
shares the readiness assessment with the saved line, checks the latest
completed repeat check by time and ID, normalises paths as fid does with
`path.Clean`, follows open approvals after a warning, and uses fid's linked
builder holds to recognise rework resuming on the allowed task. The
trusted `[actors] orchestrators` setting is from source 12.
Round 2 counts unfinished repeated checks from REST as running, checks the
judge from the readiness read, binds the affected plan decision ID and
uses the ordinary approval's human recipes from `epicplan/documents.go`.
It counts CHANGES on the current hand-off, waits for the stopped worktree's
own PR checks and saves both ledger positions before recovering approvals.

## Where each note's rule now lives

`MEMORY.md` is the notes' index and holds no rule of its own.

| Note | Now lives in |
|---|---|
| `feedback_capture_leftovers.md` | **Skill**, The record (file work you find where the orchestration doc says) and With fid (the loop files builders' "Left over"; list the tasks for `fid accept`); **build** ("Left over"); **orchestration doc** (where found work goes). Dropped: fid's own paths (the decisions record's Later list, RESET's friction log). |
| `feedback_chunk_decisions.md` | **catch-up** (`design-call.md`); the running decisions file is **grill**'s. |
| `feedback_codex_builds.md` | **Skill** (never write the product's code); **orchestration doc** (which model builds, and why). |
| `feedback_conflict_merges_use_github_ci.md` | **Orchestration doc**: a person's trade of waiting time, not a rule for every project. |
| `feedback_cross_model_reviews.md` | **Skill** step 4 (another model, or a fresh same-model session named as such) and `sessions.md` (each review posted with its exact prompt); `session.sh` (stdin always given); **orchestration doc** (models, efforts, quotas, asking before a costlier model). Dropped: the history of model changes, which the doc's current entry replaces. |
| `feedback_date_format.md` | **catch-up**; the skill's log entries are dated YYYY-MM-DD. |
| `feedback_defer_renames.md` | Dropped: about fid's V1 runner names; catch-up's minor calls cover naming. |
| `feedback_delegated_loop_answers.md` | **Skill**, Delegation and With fid; **orchestration doc** (the delegation, with date and scope); **catch-up** (the `fid answer` line). |
| `feedback_draft_reasons_facts_only.md` | **catch-up** (facts-only reasons); **skill**, The record (ask before filing work you infer), the part catch-up left to orchestrate. |
| `feedback_explain_mechanism_first.md` | **catch-up** (`design-call.md`). |
| `feedback_gated_approve_merge.md` | **catch-up** (`gated-line.md`, With fid); the skill's step 5 points there. |
| `feedback_line_budget_is_a_guide.md` | Dropped: fid's RESET line budgets; not orchestration. |
| `feedback_merge_order.md` | **Skill** step 5 and `rehearse.sh`. |
| `feedback_no_fid_features_in_workflow_doc.md` | Dropped: about fid's retired V1 workflow doc. |
| `feedback_no_fid_writes_during_loop.md` | Dropped: jig's `loops/README.md` owns it. |
| `feedback_no_question_tool_for_cli.md` | **catch-up** (`design-call.md`). |
| `feedback_say_ready_to_merge.md` | **catch-up**; the skill's step 5 ends on its line. |
| `feedback_settle_minor_questions.md` | **catch-up** (minor calls). |
| `feedback_shortcuts_vs_speed.md` | **Orchestration doc** (Reports): how one person weighs options. |
| `feedback_trust_fid_check.md` | The **reviewer** (`AGENT.md` step 3) and **build**; **skill** With fid (name the `fid check` record in a reviewer's prompt). |
| `feedback_watchers_die_with_session.md` | **Skill** step 1 and With fid (close an epic only once its last task is done); `after-merge.sh`. |
| `project_actions_minutes.md` | Dropped: fid's repository and CI; each project's CI goes in its **orchestration doc**. |
| `project_briefs_in_repo.md` | **plan-work**; the skill's step 2 points there. |
| `project_ci_no_integration.md` | Dropped: fid's CI, recorded in fid's `AGENTS.md`. |
| `project_fid_reset_direction.md` | Dropped: fid's history, in its `RESET.md`. |
| `project_mutation_sweep.md` | **build** (`mutation-sweep.md`); **skill** step 4 (close the whole kind). |
| `project_no_backcompat_yet.md` | Dropped: a fid product fact. |
| `project_overnight_orchestration.md` | **Skill**: a fresh builder per task, separate worktrees, merge only after review and green CI, usage limits, the stop-and-ask rule (`sessions.md`); **build** (no force-push). Dropped: fid's timings and resuming subagents. Stacking, approved for one session only, would be a dated **orchestration doc** delegation. |
| `project_runner_naming.md` | Dropped: fid's V1 names. |
| `reference_durable_orchestration_notes.md` | **Skill**, The record, and the `.orchestration/` folder. |
| `reference_fid_ledgers_repo.md` | Dropped: a personal repository; fid's backup target is part of the project's fid setup. |
| `reference_golangci_cache_worktrees.md` | Dropped: a Go tool quirk in fid's repository. |
| `reference_push_over_https.md` | **Orchestration doc** (This machine); **skill** step 3 (you push and open the PR). |
| `user_factory_not_slop.md` | **Skill**, Delegation (widen only with the evidence and a way back). |
| `user_review_strengths.md` | **catch-up** (disagreements first; behaviour, policy and usage); **skill** With fid (never show a sealed judge call early). |

One standing rule was in the run log but not the notes: Mark's Claude usage
limit allows at most two Opus sessions beside the orchestrator's own (O629).
It belongs in Mark's **orchestration doc**, under Sessions.

## Use

- 2026-12-15: PR #18 fix round 5 rehearses every open PR and adds a manual
  path when Python is absent. Scratch regressions cover retargeted PRs,
  non-default merges, blank or multi-line check names, hidden untracked
  files, copy paths containing `..`, an empty loop pin, global git hooks
  and a missing required check with a multi-argument precondition. The suite
  isolates HOME, XDG config and system git config. These remain scratch trials.

- 2026-12-15: PR #18 fix round 4 adds scratch regressions for a hold or
  expiry during the delegation comment, expiry during the precondition,
  open PRs sharing a head, merge-parent loop comparisons over 100 files
  and moves out of `loops/`, intervening loop changes, missing comparison
  history, task/epic and repository restart binding, ignored run logs,
  watcher git isolation, colon scratch roots, stub resolution and copy
  destinations inside git metadata. These remain scratch trials.

- 2026-12-15: PR #18 fix round 3 adds scratch regressions for failed temp
  allocation, same-name jobs from other events, a mismatched merge identity,
  expiry during CI, a resumed watcher after a loop change, git settings
  inherited by the real loop's review checkout, approval PR/head binding,
  writers starting during a ledger copy, colon paths, and delegation comments
  on queued or refused merges. The gh stub checks every `--jq` expression.
  These remain scratch trials, not a real orchestration task.

- 2026-12-15: PR #18 fix round 2 tests the copy helper itself under
  inherited git settings, escaping ledger links and diverging branches;
  named checks arriving late, push-event jobs, draft withdrawal and bound
  hand-offs; both loop worktrees with the real review checkout; failed
  status reads; strict repository/SHA queries and the 1,000-run limit;
  and the suite under a symlinked `TMPDIR`. These remain scratch trials.

- 2026-12-15: PR #18 fix round 1 adds raw-state CI regressions, a hold
  placed during the CI wait, exact-commit restart and worktree checks, current
  approvals on distinct epics, an answered-question continuation, uncertain
  comment retries, fresh ledger copies and a poisoned-caller regression.
  These are scratch trials, not a real orchestration task.

- 2026-12-14: an author trial, not a real task. `tests/orchestrate_scripts_test.sh`
  ran the scripts against scratch repositories with stub `gh` and `fid`, and
  one mutation per guard in a scratch copy showed the tests fail when a guard
  is removed; `fid-judge.sh` read a revealed judge round from fid's ledger.
  The item's PR shows the orchestration doc the skill would start for kauri.
- 2026-12-18: kauri's first Phase 0R task exposed an orchestrator arranging
  reviews by hand for Routine work because its AGENTS.md predated fid's
  lanes. Source 8 records that report; v0.1.1 clarifies the loop's review
  ownership and the filing-time lane raise. The fix's live use follows
  kauri's upgrade.
- 2026-12-27: fid had GPT-6.3 Astra read two draft plans cold. Both plans
  changed for the better, but one task still failed eight reviews after
  three reads, one of which had raised a point it later needed. Hence step 2's
  read for riskier epics only, with every point answered. As reported by
  fid's orchestrator in its review of the proposal behind source 10.

- 2026-12-31: the original helper and hand-over had run through the previous
  day in fid. The guide and NOW.md record the merge follow-ups for #341 and
  #345 and the running work for FID-3ce354 and FID-43beae. This port was
  exercised against scratch repositories and stub fid and gh, including
  a non-main default branch, Routine and Assured policies, sealed judge
  calls and watcher restarts.

## Notice

The adaptations from sources 4, 5 and 6 keep their MIT notice; the three
projects use the same text.

```text
MIT License

Copyright (c) 2026 Matt Pocock
Copyright (c) 2026 Lauren Tan
Copyright (c) 2025 Jesse Vincent

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
