# jig's default loop

`python3 /path/to/project/loops/loop.py` runs in a fid project's build
worktree. Use Python 3.9 or later, a POSIX system, git, fid, authenticated gh,
and the configured agent CLIs (Codex by default; Claude is also supported).
Python uses only the standard library. Copy this whole folder into the
project, alongside jig's installed `.agents/skills/` and reviewer in
`.codex/agents/reviewer.toml` or `.claude/agents/reviewer.md`. The project
owns its copy after installation. fid keeps its own loop.

Set the GitHub repository explicitly before starting. From the project:

```sh
export LOOP_GH_REPO="$(gh repo view --json nameWithOwner --jq .nameWithOwner)"
export LOOP_BACKLOG_EPIC='<project backlog epic ID>'
python3 loops/loop.py
```

`LOOP_GH_REPO` is required at startup. `LOOP_BACKLOG_EPIC` has no default;
it is needed only when a builder reports left-over work. If it is unset or
blank then, the loop stops before filing or publishing, parks the interrupted
build and backs up. Set it and restart to resume. Reports with no leftovers
need no backlog setting.

Run `sh loops/selftest.sh` (or `python3 loops/selftest.py`) from the project
root. The self-test needs only Python, git and POSIX sh; fid, gh and agents
are stubs, and Go and network services are not needed. Source commits,
licences and differences from fid are in [SOURCES.md](SOURCES.md).
Fixtures and their children drop inherited `GIT_*` settings and ignore
global and system git configuration, including signing settings.

The self-test launches small stubs from `selftest_stubs.py`, so each fid,
gh or agent call avoids importing the test framework. Heartbeat scenarios
coordinate through FIFOs in their temporary repository instead of sleeps.
Scenarios have no separate wall-clock timeout: the caller or project check
owns the watchdog. The loop's five-second version probe and three-minute
retry budget are unchanged.

Before starting, initialise fid, configure a backup target and git identity, authenticate gh,
and refresh `origin/<default>` yourself (`git fetch origin`). The loop reads
that local policy and base; it never fetches. Set `origin/HEAD` to the default
branch. Approved briefs named by each task's `spec_md_path` must already be
on that branch. The project's AGENTS.md names its test commands. Start with
a clean build worktree for new work; interrupted work may have changes to resume.

Several loops may run, each in its own build worktree. Give each its own
`LOOP_EPIC` to scope work selection and draft PR readiness to that epic.
fid's check slots keep full suites from overlapping by default. User config
`[checks] max_parallel` can raise the number of concurrent checks per ledger
for faster hardware (default 1).
Builders run targeted tests while working, and full suites only through
`fid check` after their last commit, as `prompts/builder.md` requires.
People and an orchestrator may use fid at the same time as the loops: reads, issue writes,
acceptance and interactive approvals share the ledger across worktrees.
Prompts and network calls hold no journal write lock. Writes and reads that
need catch-up wait up to 30 seconds; fresh reads do not wait.

fid's [LOOP_CONTRACT.md](https://github.com/mbell-nzl/fid/blob/226f8f495b818038d9528c1e3423fde2f4fb74e0/docs/specs/LOOP_CONTRACT.md)
defines the contract. [contract.json](contract.json) is an exact copy of its
machine-readable declaration at that commit, bundled so the loop needs no
fid source checkout or project copy of fid's docs. Every fid call uses
`--json` and is checked against this `fid-cli.v2` declaration, starting with
the first `next` at startup. Update the snapshot from fid when updating the
supported contract. A contract mismatch, unknown
kind or waiting kind, missing declared field, invalid/empty JSON or unexpected
nonzero exit stops the loop with the reply quoted. Empty output never means
no work. Every batch `done` outcome is printed, including refusals and
unavailable GitHub observations; a batch's exit 0 does not imply completion.
A valid refusal with `error.retryable: true` retries the exact same command,
including its retry key, after 1, 2, 4, 8, 16 and then 30 seconds. Each retry
is printed. A three-minute elapsed budget includes the refused calls and
backoff; exhaustion stops loudly, using the usual interruption handling.
Other failures stop immediately. The retryable public codes are
`lock-unavailable`, `repository-unavailable`, `done-not-merged`,
`done-ci-waiting`, `done-ci-not-green`, `done-observation-stale` and
`github-unavailable`. Batch `done` returns its per-task refusals in a
successful result (exit 0), so those outcomes are printed and reconciled on a
later batch call without entering the top-level refusal retry path. Contract
and operation mismatches are never retried. This does not change `fid-cli.v2`.

`usage record` is the one non-gating call: its failures are printed and the
loop continues, because usage is insight rather than an evidence gate.

A run proceeds as follows:

1. Read `next` to check the contract, then reconcile completed work with
   batch `done`. Keep a detached review worktree beside the build worktree,
   outside git metadata. Each build worktree has its own review worktree
   and outputs.
2. Peek in the review worktree as the reviewer. Claim primary reviews as the
   reviewer, separate reviews as the separate reviewer and judge work as the judge;
   claim other work in the build worktree as the builder. `LOOP_EPIC` scopes
   all selections. fid keeps a handed-off task in its build worktree for
   rework, so the second worktree is necessary.
3. For `new`, start the task and create `<brief stem, else fid ID>-<title
   slug>` from `origin/HEAD`, dropping a leading stem from the title before
   making the slug (`2.6 Usage capture` becomes `2.6-usage-capture`).
   If git rejects the stem-based branch name, use the fid ID in its place
   (`.gitignore Update rules` becomes `<fid ID>-update-rules`).
   For `resume`, continue the kept work. For
   `rework` caused by `default-conflict`, merge the declared default ref
   first; the fixer resolves any merge conflicts. Pass the task's ID, title,
   acceptance criteria and spec path from `show`, the brief's contents,
   earlier findings from `review list`, the answer and rework allowance.
4. Run a fresh builder/fixer agent. Send an initial heartbeat, then renew at
   `heartbeat_interval_seconds` in a thread while the agent runs. A stale
   heartbeat terminates the agent process group and stops loudly. A renewal
   failure reported as the agent exits also stops before publishing. Give Codex
   writable roots for the worktree git directory, the common git directory
   (shared objects/refs), and this session's output directory. An agent must
   commit its changes and write a report with a `What to read first:` line
   naming the files a reviewer should read first; the loop never commits for it.
5. After every agent session, successful or failed, record its clean stdout
   through `fid usage record --tool codex|claude --tool-output <file>` with
   the session ID and actor, before recording
   a review round or parking a failed build. Before starting the agent, ask
   its executable for `--version` and pass a successful response as
   `--tool-version`; version-probe failure leaves that flag out. fid prefers
   a version embedded in Claude stream output. Usage refusals and failures
   are printed without stopping the loop.
6. If the agent parked waiting for a person, leave the task parked and move
   on. Otherwise require a clean tree. After rework, including a resumed fix
   with open findings, read the fixer's `LOOP_ANSWERS` JSON list and record
   each answer or minor/nit deferral through fid as the builder. Validate the
   whole file first; malformed or missing files and refused responses stop
   loudly. Commands have no retry key, so skip findings whose `review list`
   responses already include this builder, even after a partial recording
   and restart. fid posts the comments; print pending delivery warnings and
   continue. Deferrals create tasks awaiting Mark's `fid accept`.
   The builder uses targeted tests while working and runs the required checks
   once through `fid check` with its own hold after its last commit. Read
   `show` before the loop's check: if every check with `required: true` has
   `satisfied: true`, print the reuse line and skip the second run; otherwise
   run `fid check`. The same flow covers rework and resume. Hand-off still
   refuses without the required receipts on the current tree.
   File the report's `## Left over` items as discovered tasks in the configured
   backlog epic before publishing. Use one top-level bullet per task, with a
   title on its first line and indented continuation lines for details; `None.`
   means no work. Numbered top-level items are also accepted. An absent section
   is treated as empty for older reports. Handle repeated sections in place.
   After a bullet, any indented line is detail, including a fence; only an
   unindented nonblank line ends the item. Outside that detail, a backtick or
   tilde fence at zero to three ASCII spaces starts an example kept whole
   as prose. As in v0.1.0, later backticks on that opening line do not
   prevent it from opening a fence, even when they form a matched span.
   Keep other lines, including prose and empty bullets, unchanged and in order
   after the filed items in each section. Drop a bare `None` or `None.` line
   only outside fenced blocks in a section that files tasks. A section that
   files no tasks stays exactly as written. Before creating a task, check its
   title and folded criterion against fid's text limits: 512 and 4096 UTF-8
   bytes respectively, with no embedded ASCII control characters. Keep an
   item that fails either check unchanged with the other retained text, and
   continue filing the remaining items. Only LF separates physical lines;
   a CR immediately before LF is part of the line ending. Formatting whitespace
   follows Python's `str.isspace()` except for the characters `str.splitlines()`
   treats as line breaks. Use it for separators, indentation and trimming,
   preserving v0.1.0's item text and retry keys for Unicode spaces. Other
   characters stay in the item through preflight. Retained lines keep their
   original bytes, including CRLF. Reports containing a non-LF line-break
   character (bare CR, VT, FF, `\x1c`–`\x1e`, NEL, U+2028 or U+2029) are exempt
   from v0.1.0 compatibility: LF-only splitting can change their tasks,
   criteria and retry keys. Every other report v0.1.0 filed gives exactly
   the same requests. This difference matters to a filing interrupted by the
   upgrade itself. Log one line when text is kept;
   report wording never stops the loop. Each task is created as the agent
   builder, at Standard, with the complete item as criterion 1 (continuation
   lines folded to spaces for fid's single-line `--text`) and a `discovered_from` link to the
   source. The tasks wait for a person's acceptance; the loop never accepts them.
   The backlog must allow tasks without a sequence. Malformed configuration or
   a refused write stops the loop through its usual interruption handling.
   Retry keys depend on the source task and item text, so interrupted writes,
   changed sessions/heads, reordered items and repeated hand-offs reuse the same
   tasks and finish missing criteria/links. Keep the backlog and builder actor
   settings stable while retrying an item; changed requests under an existing
   key refuse. The original `report.md` is retained; `pr-body.md` lists each
   discovered task ID alongside its item. Both PR creation and updates use it.
   Orchestrators no longer file builder leftovers by hand.
   The loop ships `selftest_leftovers_v010.json` beside its self-tests: frozen
   v0.1.0 requests from jig commit `6ae2ef9`, with full named cases and
   completion flags and per-report digests for the generated corpus. Completed
   reports require exact requests; only interrupted filings use a completed-task
   prefix. Non-LF line-break exceptions have separate frozen cases.
   Copy the fixture when updating an owned loop; compatibility checks need no
   jig history or `main` branch.
   Push to origin, open
   a draft PR with the report as its body (or reuse the branch's open PR),
   and hand off. A new PR's title uses the oldest `feat` commit subject in
   `origin/<default>..HEAD`, or the oldest commit subject when there is no
   `feat`, plus ` (<brief stem, else fid ID>)`. Reused PRs keep their
   title and get the latest report as their body. Builds must
   use a task branch. Keep that branch across the agent session and check it
   again immediately before pushing; main, the default branch, a detached
   head or an agent switching branches stops the loop.
   A successful agent that leaves uncommitted changes stops
   the loop and parks an interruption.
7. For `review`, check out exactly the handed-off head detached in the
   review worktree, and run a fresh reviewer for the declared stream and
   every required profile. Its required checks have already passed on the
   hand-off head's tree; fid refuses hand-off otherwise. The reviewer reads
   the change, runs focused tests and probes with overlay mutations, and
   does not rerun full suites. Require a clean tree and the same head
   afterwards.
   Before recording, read `fid review list` again and drop dispositions of
   findings already closed, printing each dropped finding ID. Keep other
   dispositions for fid to validate, including unknown IDs. Record the
   filtered JSON with `fid review record`; fid posts the canonical PR
   comment. The reviewer's text fields are GitHub Markdown, with backticks
   around commands, paths, test names, flags, identifiers and literal output;
   verification is a short list of commands and results.
   At startup and when idle, read `status` for tasks awaiting a
   person's approval or merge, then read their latest hand-off PR from `show`.
   With `LOOP_EPIC` set, use `show.issue.parent_id` to include only that epic's
   tasks; tasks in other epics and tasks without an epic stay draft.
   Mark those draft PRs ready so CI runs. This includes tasks requiring no
   review and retries a failed ready action on restart, after required
   reviews have been recorded. Already-ready PRs stay ready. Review streams are selected
   by fid. Separate review context excludes primary rounds and findings,
   except open majors with their evidence, fix and responses. Mark reads
   `fid status`, approves when needed and merges; this loop never merges.
8. For `judge`, check out the hand-off head in the review worktree and run
   a fresh judge with the whole diff, brief, PR and fid receipts. Before
   launching it, read the hand-off PR through `gh pr view --repo` into
   `context.pr`, including its body, comments, reviews and head/base branch
   names and commit IDs. A failed PR read stops the loop before launch.
   The judge uses this snapshot because its sandbox cannot reach GitHub.
   Record its `merge` profile round with MERGE or HOLD and reasons. fid seals the call
   until Mark approves, merges (when observed), or records `fid hold`; then
   it reveals the comparison and delivers the comment. The shadow judge
   never creates rework, changes a lane, waits for CI or merges. Readiness
   still follows approval/merge status independently of its call.
9. Back up after each item, including a waiting park or interruption. At
   `none`, print the `waiting` object as the reason, reconcile with batch
   `done` again and exit 0. `waiting: null` means there is no declared wait
   for this worktree. Dependencies, caps and acceptance remain fid's rules.

Agent failure (including a usage limit) and Ctrl-C stop the agent's process
group, even after its leader has exited, park the build hold as interrupted,
back up and exit nonzero. The next
run resumes that work in its original worktree. Review holds lapse freely;
`park` is for build holds. A restart with a live review hold reuses that hold
and reruns the review in a fresh session. While fid reports `hold.model`,
the loop checks it against the selected model for reviews and judges.
A mismatch stops before heartbeat, launch or recording:
restart with the hold's model or let the hold lapse before using the new
model. `hold.model` is not declared in fid's loop contract yet; a claim with
only `hold.id` continues as before, without this check.
If the separate actor differs, the
loop also peeks as that actor when the review worktree is waiting for review,
so it can recover a held separate review. Parking and backup failures are
printed separately.
The loop stops on other command failures as well; inspect the quoted reply
and retained outputs before restarting. It does not blindly retry commands.

| Environment setting | Default / meaning |
|---|---|
| `LOOP_FID` | `fid`; a single executable path |
| `LOOP_GH_REPO` | Required; the project's explicit owner/repository passed to gh |
| `LOOP_EPIC` | Unset; scope both worktrees' `next` calls, draft PR readiness and epic validation checks to this epic when set |
| `LOOP_BACKLOG_EPIC` | Unset; destination for builder leftovers, independent of `LOOP_EPIC`; required when a report has leftovers |
| `LOOP_BUILDER_ACTOR` | `agent:sol-builder` |
| `LOOP_JUDGE_ACTOR` | `agent:sol-judge`; all three role actors must differ |
| `LOOP_JUDGE_MODEL` | `openai/gpt-6.1-sol` |
| `LOOP_JUDGE_COMMAND` | Same default Codex command, with the judge prompt |
| `LOOP_JUDGE_USAGE` | `codex`; `claude` or `none` also accepted |
| `LOOP_REVIEWER_ACTOR` | `agent:sol-reviewer`; must differ from the builder |
| `LOOP_BUILDER_MODEL` | `openai/gpt-6.1-sol`; attribution as family/model |
| `LOOP_REVIEWER_MODEL` | `openai/gpt-6.1-sol`; same-model fallback, fresh session |
| `LOOP_BUILDER_COMMAND` | `codex exec --json -m {model} --add-dir {git_dir} --add-dir {common_dir} --add-dir {output_dir} -` |
| `LOOP_REVIEWER_COMMAND` | Same command; receives the reviewer prompt |
| `LOOP_BUILDER_USAGE` | `codex`; `claude` or `none` also accepted |
| `LOOP_REVIEWER_USAGE` | `codex`; independent of the builder format |
| `LOOP_SEPARATE_REVIEWER_ACTOR` | `LOOP_REVIEWER_ACTOR`; must differ from the builder and judge; may equal the reviewer |
| `LOOP_SEPARATE_REVIEWER_MODEL` | `LOOP_REVIEWER_MODEL`; attribution for the separate stream |
| `LOOP_SEPARATE_REVIEWER_COMMAND` | `LOOP_REVIEWER_COMMAND`; receives the same reviewer prompt |
| `LOOP_SEPARATE_REVIEWER_USAGE` | `LOOP_REVIEWER_USAGE`; `codex`, `claude` or `none` |
| `LOOP_REVIEW_WORKTREE` | Absolute path `<build worktree>-review`; retained between runs |

Each separate setting falls back independently when unset. With all four
unset, both streams use the reviewer settings. For example, to run primary
reviews on Astra and separate reviews on Sol using the default Codex command:

```sh
export LOOP_REVIEWER_MODEL='openai/gpt-6.3-astra'
export LOOP_SEPARATE_REVIEWER_MODEL='openai/gpt-6.2-sol'
export LOOP_SEPARATE_REVIEWER_ACTOR='agent:sol-separate-reviewer'
```

The selected actor and model apply to the claim, agent session, heartbeats,
review round and usage attribution. A claim that differs from the peek in
task, hand-off or stream stops the loop before launching an agent.
Before recording any review round, including a judge call, the loop sets
`reviewer.actor` and `reviewer.model` in its JSON to the selected values.
If either was missing or different, one log line names the replacements.
The round's other fields are kept, apart from dispositions of already closed
findings, which are dropped as described above. The output stream must still
match the requested work. Duplicate JSON keys at any depth stop the loop
before correction or recording. The agent's `review.json` stays exactly as
written; the loop sends a sibling `review-input.json` to fid, encoded as
compact UTF-8 JSON to avoid expanding Unicode text against fid's 1 MiB
input limit. Both files remain available if fid refuses the round.

Before any fid call, the loop validates the builder, reviewer, separate
reviewer and judge settings. Every `LOOP_*_COMMAND` must name an executable,
regardless of usage format. When a role's `LOOP_*_USAGE` is `codex` (the default), its
`LOOP_*_COMMAND` must include a separate `--json` argument after the executable,
including commands that invoke wrappers. A missing flag stops startup with both setting names
and the required flag, before any work is claimed. The `claude` and `none`
usage formats do not require this flag.

Agent command settings are split with `shlex`, then each argument is
formatted. They are executed directly, without a shell. `{model}` is the
model portion after the family; `{git_dir}`, `{common_dir}` and `{output_dir}`
are absolute paths. To use another provider, set its command and full model
attribution and usage format together. For Claude use
`claude -p --output-format json` or
`claude -p --output-format stream-json --verbose`, with `LOOP_*_USAGE=claude`. A wrapper may read the exported context variables;
stdin contains the prompt, context JSON and approved brief. Any usage-limit
wrapper must return nonzero. Agent stdout goes to `agent.stdout` and stderr to `agent.stderr`, so
diagnostics cannot contaminate usage JSON.

Codex's sandbox writes only to its workspace and the `--add-dir` roots. If
the repository's `.codex/config.toml` points tool caches outside the worktree,
add those configured directories to all command settings. For example, if
all those caches are under `/path/to/shared-caches`:

```sh
export LOOP_BUILDER_COMMAND='codex exec --json -m {model} --add-dir {git_dir} --add-dir {common_dir} --add-dir {output_dir} --add-dir /path/to/shared-caches -'
export LOOP_REVIEWER_COMMAND="$LOOP_BUILDER_COMMAND"
export LOOP_JUDGE_COMMAND="$LOOP_BUILDER_COMMAND"
```

Each item retains `prompt.md`, `context.json`, `agent.stdout`, `agent.stderr`, and the agent's
`report.md`, `answers.json` or `review.json` under
`<build git directory>/fid-loop/runs/<session UUID>/`, outside tracked files.
The loop prints this directory before launching the agent. Agent environment
variables name the exact session and output files:

| Exported to agents | Meaning |
|---|---|
| `LOOP_FID` | The loop's fid executable, defaulting to `fid` |
| `LOOP_ACTOR`, `LOOP_MODEL` | Actual actor and full model attribution |
| `LOOP_HOLD`, `LOOP_SESSION` | Opaque fid hold and fresh session UUID |
| `LOOP_CONTEXT` | JSON containing `work`, `task`, `reviews`; judges also receive `receipts` and `pr` |
| `LOOP_REPORT` | Builder/fixer's completion report path |
| `LOOP_ANSWERS` | Fixer's JSON list: `{"finding_id":"...","answer":"..."}` or `{"finding_id":"...","defer":"<task title>"}` per addressed finding; `[]` when none |
| `LOOP_REVIEW` | Reviewer's or judge's original JSON path (`review.json`); the loop prepares `review-input.json` beside it for fid |

Reports and prompts are retained for diagnosis, not used as a second task
database. A restart reads fid's current state and recorded reviews again.
Minor findings left open after APPROVE receive no fixer session yet and
therefore no automatic answer.

For tests or probes, isolate `XDG_CONFIG_HOME` and `XDG_CACHE_HOME`, provide
stub agents and gh on PATH, and use only temporary git and backup remotes.
Never run the installed fid, a built fid, or this loop against the project's
live checkout during builder tests: every worktree shares its ledger in the
git common directory. A builder may use that live ledger only for a waiting
park and `fid check` with its own hold, as the builder prompt describes.
`selftest.sh` creates its own repositories; no real agent, gh or network
service is invoked. fid's Go policy tests and integration journeys remain
in fid and are not shipped here.

To use Claude Opus as the judge while keeping the builder and reviewer:

```sh
export LOOP_JUDGE_COMMAND='claude -p --model {model} --output-format json'
export LOOP_JUDGE_MODEL='claude/opus-4-6'
export LOOP_JUDGE_ACTOR='agent:opus-judge'
export LOOP_JUDGE_USAGE='claude'
```

The judge context adds `receipts` (the full `fid show` result) and `pr` (the
loop's `gh pr view` snapshot) to `work`, `task` and `reviews`. `pr` contains
`url`, `title`, `body`, `comments`, `reviews`, `headRefName`, `headRefOid`,
`baseRefName` and `baseRefOid`. Only redacted fid review reads enter agent
context. The judge uses `LOOP_REVIEW` for its JSON and records usage with role
`judge`.
