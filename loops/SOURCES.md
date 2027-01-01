# Default loop: sources

## Sources

| Source | Commit | Licence | What was used |
|---|---|---|---|
| fid: `loops/loop.py`, `loops/prompts/`, `loops/README.md`, `loops/selftest.py`, `loops/selftest_stubs.py`, `loops/selftest_leftovers.py`, `loops/selftest.sh` | `226f8f495b818038d9528c1e3423fde2f4fb74e0` | MIT, Mark Bell; checked fid's root `LICENSE` | Copied the loop, all three prompts, README and standalone tests, then made the changes below. |
| fid: `docs/specs/LOOP_CONTRACT.md` and D2 in `docs/reset/2026-10-31-reset-decisions.md` | `226f8f495b818038d9528c1e3423fde2f4fb74e0` | MIT, Mark Bell | fid owns the contract; jig ships one default loop. Copied the exact fenced JSON declaration into `contract.json`. |
| jig: `AGENTS.md`, `docs/plan/v0.1.0.md`, `docs/briefs/loop.md`, `skills/build/`, `agents/reviewer/AGENT.md` and `docs/briefs/install.md` | `7f7ba3e310dd8c89e35869776b1321dda56bee4b` | MIT, Mark Bell; build's sources retain their own notices | Scope, shared builder habits, installed paths and the reviewer/profile interface. The merged build PR's prompt-line map guided the cuts; no external testing prose was copied into the loop. |
| jig: `docs/briefs/kauri-fixes.md`, recording kauri's Phase 0R report and Mark's decisions of 2026-12-18 | `eed61de1c8c48f850e3dd8df839f936535a8f621` | MIT; jig's root `LICENSE` | v0.1.1: report wording must never block the loop. File recognised tasks and keep everything else visible. |
| fid CLI: `issue create --help`, `issue ac add --help` and isolated input refusals; `internal/validation/text.go` and `internal/issues/ac.go` | CLI revision `7173ff27d582` (unmodified); source `052c12e54cf73ef8f7842572d60045a4eb752677` | MIT; fid's root `LICENSE` | Fix round 1: observed 512-byte titles, 4096-byte criteria and ASCII-control refusals in disposable repositories, including UTF-8 boundaries. The clean source files confirm the character domain. Wrote a Python preflight; copied no Go implementation. |
| jig v0.1.0: `loops/loop.py` | `6ae2ef98d9f4e2851b9f12c1960043a22f46f64f` | MIT; jig's root `LICENSE` | Fix rounds 3–5: captured requests into `selftest_leftovers_v010.json` using the unmodified parser and filer with a fid-domain stub. Twenty-six named compatible cases and four decided line-break exceptions keep full requests. The unchanged 883 accepted generated reports record completion, exemption, request counts and SHA-256 digests: 876 completed reports require exact requests; seven interrupted filings compare completed-task prefixes. No legacy code runs in the shipped test. |
| jig: `docs/briefs/review-models.md` | `91aa224` | MIT; jig's root `LICENSE` | v0.1.2: four independent separate-reviewer settings, startup validation and claim identity checks. This is the reference for fid's later copy. |
| fid: `internal/doneeval/reviews.go`, `internal/reviewrecord/admission.go`, `internal/next/review.go`, `internal/next/order.go` and `internal/next/next.go` | `24ddab08d9d8a0dfa3540418c372ce338f48b364` | MIT; fid's root `LICENSE` | Read on 2026-12-20: one due stream per task; separate sessions may share an actor; a live review claim is reused for its actor and makes the worktree wait for other actors. Used these rules for routing and restart tests; copied no Go code. |
| fid: `internal/next/review.go`, `internal/next/next.go`, `internal/usagerecord/parse.go` and `internal/usagerecord/parse_test.go` | `24ddab08d9d8a0dfa3540418c372ce338f48b364` | MIT; fid's root `LICENSE` | Fix round 1: reused review holds return their original model; check it before running. Claude result usage requires both cache counters; corrected the process fixture. Copied no Go code. |
| fid: `docs/specs/LOOP_CONTRACT.md` and `internal/next/review.go` | `c694092b5f0d01fc8c7eebe1c2e1221065d3e730` | MIT; fid's root `LICENSE` | Fix round 2: the contract declares `hold.id`, not `hold.model`; check a reported model but preserve ID-only replies. A live judge claim also retains its original model; seeded that case in the process tests. Copied no Go code. |
| fid: `cmd/fid/review_input.go` and `internal/reviewrecord/record.go`; jig: `docs/briefs/kauri-fixes.md` | fid `c694092b5f0d01fc8c7eebe1c2e1221065d3e730`; jig `eed61de1c8c48f850e3dd8df839f936535a8f621` | MIT; each project's root `LICENSE` | Fix round 3: fid accepts an omitted reviewer model; Mark's rule keeps report wording from blocking the loop. Set the known actor and model before recording and log replacements. Read fid's judge input requirements to correct the fixture and test preservation of its verdict and reasons. Copied no Go code. |
| fid: `internal/cli/input_validate.go`; Astra's reconciled round-4 findings on `58ff2f0` | fid `c694092b5f0d01fc8c7eebe1c2e1221065d3e730` | MIT; fid's root `LICENSE` | Fix round 4: preserve fid's refusal of duplicate keys at any depth before normalising review JSON. Use compact UTF-8 for its 1,048,576-byte input limit. Keep the original agent output and pass a separate input file to fid. Process regressions cover duplicates, the byte boundary and retained files after refusal. Copied no Go code. |
| fid: `loops/loop.py`, `loops/selftest.py` (FID-fae134, fid #352) | `a13101cc01ef43d6abf890755e63d28b064c225b` | MIT; fid's root `LICENSE` at this commit | v0.1.3: copy the work reply and omit its queue from agent sessions. Copy the four-role context and prompt regression, including full comparison of the remaining work fields. |
| fid: `loops/prompts/builder.md`, `loops/selftest.py` (FID-f4c48f, fid #350) | `733d87e7c5d16f2509ce24a8ccfca12cda8f48a0` | MIT; fid's root `LICENSE` at this commit | v0.1.3: copy the long-wait instructions for builders and the assertions for all four sentences. |

fid's source checkout is `/home/mark/projects/fid`. The original copied
source paths were clean when read on 2026-12-14. Its loop's last changing commit was
`f3baef41768d07bbb01942662bc9203883232a95`; the source revision in the table
also includes the later kit decisions.

## Differences from fid's copy

| File | Change and reason |
|---|---|
| `loop.py` | Read `contract.json` beside the script instead of fid's adjacent documentation. This keeps the same required fields and kinds without requiring fid's checkout or docs in every project. `fid-cli.v2` startup and reply guards are unchanged. |
| `loop.py` | Remove the `LOOP_GH_REPO` default and require a nonblank explicit repository before any fid call. A project can obtain it with `gh repo view`; no repository is guessed. |
| `loop.py` | Remove the `LOOP_BACKLOG_EPIC` default. The existing blank-setting refusal now also handles an unset setting, only when a report has leftovers. Filing, stable keys, answers, parking and backup otherwise stay the same. |
| `loop.py` | Check renewal errors again after joining the heartbeat thread. A successful agent followed by a failed in-flight renewal stops before publishing. This deliberately differs from fid's copy; its corresponding fix is tracked as `FID-154af8`. |
| `loop.py` | Use `<stem>-<slug>` task branches and PR title suffixes ` (<stem>)`. Drop fid's `reset-` prefix and `RESET` label so other projects need no RESET item. If git rejects the stem-based branch name, replace the stem with the task ID. Subject selection and reuse of existing PR titles are unchanged. |
| `prompts/builder.md` | Point to the installed `build` skill for reading, scope, testing, committing, decision escalation and reporting. Remove fid's Go commands and package bans; the project's AGENTS.md owns its commands. Retain loop-specific check/hold/retry syntax, failed-check exits, answers, ledger isolation, parking, report path, lane/rollback and leftover ingestion rules. |
| `prompts/reviewer.md` | Name the installed jig reviewer and `review-code` / `review-test-adequacy` profiles. Keep fid's JSON as the output instead of the reviewer's Markdown format. Explain the supplied inputs: acceptance criteria and brief state the claim, the hand-off ID records that the lane's required checks passed on this head, and loop settings provide the model. No PR description is supplied, so a missing body is not a finding. Replace fid-specific full-suite examples with the same general prohibition; focused tests and overlay probes remain. |
| `README.md` | Describe installation and prerequisites for any fid project, explicit project settings, the bundled declaration and fid's contract authority. Replace fid-only documentation/build targets and live-checkout wording with project instructions. All runtime settings and the inherited workflow remain documented. |
| `selftest.py` | Add startup repository and process-level missing-backlog guards. Update builder expectations to the build pointer. Check installed reviewer paths, profile mapping, JSON output and input handling in both delivered review streams. Share one isolated environment across all git fixtures and children: drop inherited `GIT_*`, `LOOP_*` and `STUB_*` settings; ignore global/system git config, including signing; isolate XDG state. A regression snapshots a disposable caller repository under inherited git routing and signing settings, covering the process, context and naming fixtures. fid's corresponding isolation fix is tracked as `FID-c01db1`. Extend the synchronisation test to successful agents and failed renewals, driving the publishing boundary. Test generic branch/PR names and invalid-stem fallback with real git history and branch creation. Use Mark's name and an empty fixture git email; generalise the watchdog comment. |
| `selftest_leftovers.py` | Replace the old default-backlog assertion with refusal-before-filing when unset, as the brief requires. Keep explicit-backlog filing/retry tests and both invalid-configuration and empty-report coverage. |
| `selftest_stubs.py` | Add a builder-leftovers scenario, with a satisfied check and normal heartbeat, so the real loop reaches the missing-backlog guard and exercises interruption handling. Use a generic branch name in the PR snapshot fixture. |
| `contract.json` | Add the exact fid-owned JSON block, without changing or extending the contract. |
| `.gitignore` | Ignore Python's generated `__pycache__/` so direct self-test runs leave no untracked bytecode. |
| `SOURCES.md` | Add provenance, this difference list and the MIT notice so copies retain their source and licence. |
| `loop.py`, `selftest_leftovers.py`, `README.md` (v0.1.1) | From kauri's report and Mark's 2026-12-18 decisions: handle every real Left over section in place, file and deduplicate bullets, keep other text in order after task references, and log retained text once. Keep taskless sections unchanged; drop bare None markers only in sections with tasks. Preserve retry keys and configuration refusals. Replace format-refusal tests with pass-through and mixed-report regressions, including unchanged retry calls. This is the reference for fid's later copy. |
| `prompts/builder.md` (v0.1.1) | From the same report and decisions: make Left over the last report section, with nothing following it, while retaining the filing instructions. |

Fix round 1, from Astra's reconciled review supplied on 2026-12-18:
restore v0.1.0's initial indentation normalisation; retain fenced None lines
and keep indented inline spans in item detail (final rule in round 5 below);
validate titles and criteria
before task creation and keep rejected items with their original bytes.
The regressions freeze main's six create/criterion/link requests and seed
each interrupted journal prefix before resuming with the new filer.
Tab, NUL, DEL, UTF-8 byte boundaries, mixed retained/filed items and
operational write failures have separate coverage. `selftest.py` is
unchanged; its intermittent caller-snapshot race predates this work.

Fix round 2, from Astra's reconciled review of `939cdd4`, supplied on
2026-12-18: split report lines, titles and folded criteria on LF only, so
other line-break controls reach preflight with the whole item. Use
v0.1.0's minimum continuation indent (any space or tab) instead of a
CommonMark list model: an indented fence after a bullet is detail and
cannot hide a later bullet. Only fences outside that detail protect example
blocks, which stay whole as prose. Named regressions cover both reported
failures. A deterministic standard-library generator (seed 20261218) checks
3,000 reports for line retention, safe fid fields and exact request/retry-key
compatibility with main's parser and filer loaded through `git show`.
The generator also checks complete margin examples at indents zero to
three and exact retained bytes for unique payload lines. No dependency or
external implementation was added. Round 3 replaces the runtime main lookup
described above with the frozen fixture.

Fix round 3, from Astra's reconciled review of `7d169fd`, supplied on
2026-12-18: share one formatting-whitespace set (Python `str.isspace()` minus
all `str.splitlines()` breaks) across recognition, indentation, trimming and
deduplication. Remove only LF and one trailing CR as the physical ending;
embedded line-break characters remain until preflight. Named regressions
cover Unicode separators, initial and detail indentation, trailing spaces,
deduplication and line breaks at the start, middle and end of fields. ASCII
controls retain the complete rejected item and log it; NEL, LS and PS remain
unchanged in supported fid fields. The generated corpus includes Unicode
spaces and all non-LF line breaks, using only seeded `randrange` and `choice`.
Its corpus digest pins the inputs. The shipped 84,271-byte fixture freezes
v0.1.0's expected requests independently of the consuming repository and
Python runtime; upgrade instructions include copying it with the loop.

Fix round 4, from Astra's reconciled review of `e987bdd`, supplied on
2026-12-18: restore v0.1.0's 0–3 ASCII-space fence margin for both opening
and closing fences. Compute formatting whitespace from `str.isspace()` and
`str.splitlines()` so U+001F is included; an exhaustive Unicode test checks
the set. Frozen cases cover U+001F indentation, separators and trailing
whitespace, tab/NBSP opening and closing margins, ASCII margins 0–3 and an
extra-task regression after Foo. Retained examples are checked byte for byte.
The brief's review decision at `2df5f12` exempts reports containing non-LF
line breaks from legacy equality; CRLF remains an ending. Release and loop
instructions state the exception. Four frozen cases show the decided outcomes,
including a bare CR at EOF, which reaches preflight intact. The 169,926-byte
fixture records completion separately from the completed-task request prefix.
Completed, nonexempt filings require exact counts and digests. The line-rule
audit and its remaining differences are recorded in the round-4 PR handoff.

Fix round 5, from Astra's reconciled review of `a804111`, supplied on
2026-12-18: remove the global inline-backtick exception. Outside active item
detail, fence recognition follows v0.1.0 even when a later backtick or
matched span appears on the opening line. The active-item rule retains
round 1's indented inline-span regression. Two new frozen cases keep exact
legacy requests and example bytes. Match heading markers and text first,
then trim trailing formatting whitespace and closing hashes in plain code
to avoid excessive backtracking. Seven frozen heading cases preserve
trailing hashes, trailing and internal whitespace, and section boundaries;
a child process bounds the 100,000-space regression and requires parsing
in under half a second. The 181,774-byte fixture adds these nine named cases
without changing any earlier entry or generated expectation.

Fix round 6, from Astra's reconciled review of `000fcd9`, supplied on
2026-12-18: run the timed parser call outside a bare assertion and raise
explicitly on unexpected items, so `PYTHONOPTIMIZE=1` cannot skip the work.

`prompts/judge.md` and `selftest.sh` are byte-for-byte copies, including
their file modes. No Go test files are copied: fid's policy tests and
integration journeys stay in fid. Role/model defaults and fid calls are
retained. Runtime differences are the contract-file wiring,
repository/backlog settings, generic branch/PR names
and the post-join renewal guard above, plus v0.1.1's tolerant report filing.
No dependency was added.

v0.1.2 adds independent actor, model, command and usage settings for the
separate reviewer, each defaulting to the primary reviewer's setting. The
reviewer still peeks first; a separate stream selects the separate settings
for claiming and running. When a live separate hold makes the reviewer peek
wait, an extra peek as the separate actor recovers it. A restart reuses the
hold and runs a fresh session, as for a primary reviewer. Claimed review and
judge work must match the peek's task, hand-off and stream before launch.
While fid reports `hold.model`, it must also match the selected model before
any heartbeat, launch or recording. ID-only claims continue without this
check because the field is not yet declared in fid's loop contract. Before
recording review or judge JSON, the loop sets the selected reviewer actor
and model and logs missing or different values in one line. Other fields
remain, apart from the existing removal of dispositions for closed findings.
Duplicate keys at any depth stop decoding before any correction or recording.
The original `review.json` stays unchanged; the corrected JSON is written as
compact UTF-8 to `review-input.json` whether or not dispositions were dropped.
Both files survive a recording refusal.
A claim returning no work reconciles and
exits cleanly. Startup refuses empty commands for every usage format, and
Codex usage requires a standalone `--json` argument after the executable.
The reviewer prompt and separate-context filter are unchanged. Process
tests cover both streams, individual fallbacks, usage attribution, ID-only
claims, held reviews and judges, missing and different output attribution, invalid
settings and changed claims. The README documents the
settings and an Astra/Sol example.

v0.1.3 copies fid's queue removal and its context and prompt regression,
keeping jig's existing `agent` signature. The long-wait
paragraph is verbatim, placed after jig's required-check guidance, with the
same sentence assertions in `test_builder_check_guidance`. The two changes
have the same behaviour as in fid.

## Use

- fid's README records prior loop runs; those are source history, not new
  jig trials.
- 2026-12-18: kauri's first Phase 0R task exposed two fix-round reports
  with prose after `None.` that parked the loop before publishing. The
  brief records the report and kauri's private wrapper workaround. This
  release adds isolated regressions for that failure; kauri's upgrade and
  removal of the workaround follow after the tag.

## Notice

```text
MIT License

Copyright (c) 2026 Mark Bell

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
