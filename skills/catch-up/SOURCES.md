# catch-up: sources

## Sources

| # | Source | Commit | Licence |
|---|---|---|---|
| 1 | pstack (Lauren Tan, in `cursor/plugins`): `external/cursor-plugins/pstack/skills/ketchup/SKILL.md` and `.../bro/SKILL.md` | `c6a1d764ee9eb0308ee099e17c04e566c76128b9` | MIT, Lauren Tan (`pstack/LICENSE`); notice below |
| 2 | jig: `AGENTS.md`, `docs/plan/v0.1.0.md` and `docs/briefs/catch-up.md`, with the brief's amended decisions 2 and 6 (Mark's decision on jig #10, 2026-12-13) | `f01a16c3b6eb29c549ae25afbb37b8af5a2a8fd4`; the amendment at `8708a35641110fe0ebaf3d4d60241e1eb85a4f13` | MIT, Mark Bell; see [LICENSE](../../LICENSE) |
| 3 | fid: `docs/reset/2026-12-13-jig-skills-review.md`, decision 7, minor item 1 | `226f8f495b818038d9528c1e3423fde2f4fb74e0` | MIT, Mark Bell |
| 4 | fid's command line: `cmd/fid/approve.go`, `internal/approvalwork/preview.go` and `write.go`, and `internal/approvalrecord/record.go` (the success line; the prompt's `Hand-off` line shows the latest hand-off, which the approval binds to; any answer but the task ID, Enter included, cancels), `internal/persondecision/decision.go` and `internal/journal/id.go` (decision IDs are `PDN-` and six hex digits), `cmd/fid/answer.go`, `internal/status/text.go`, `internal/show/text.go`, `internal/reviewrecord/judge.go` and `views.go` (a judge round's `handoff_id`, and `sealed` set only while it is sealed), `internal/show/show.go` (`fid show --json` leaves out `judge_rounds` when there are none), `cmd/fid/show.go` (with `--json`, a failure goes only to standard error), `docs/specs/GLOSSARY.md` ("Merge judge and person's merge call") and `docs/specs/LOOP_CONTRACT.md` (the sealed judge), and `--help` for `approve`, `epic approve`, `done`, `accept`, `answer`, `status` and `show` | source at `226f8f495b818038d9528c1e3423fde2f4fb74e0`; help from the installed build, revision `7173ff27d582` | MIT, Mark Bell |
| 5 | The orchestrator's notes on how Mark wants reports (`notes/memory/` in the brief): `feedback_explain_mechanism_first.md`, `feedback_chunk_decisions.md`, `feedback_no_question_tool_for_cli.md`, `feedback_draft_reasons_facts_only.md`, `feedback_settle_minor_questions.md`, `feedback_date_format.md`, `feedback_gated_approve_merge.md`, `user_review_strengths.md` and `feedback_say_ready_to_merge.md` | not versioned; read 2026-12-13, and `feedback_gated_approve_merge.md` again after Mark's decision on jig #10 and after its round 2 review | Mark's own notes, unpublished; only the gated line's tested form is copied, with the reason in single quotes |

`external/` means the documented checkout at `/home/mark/projects/external`;
fid is at `/home/mark/projects/fid`. Both were clean at the commits above
when read on 2026-12-13. `gh pr merge --match-head-commit` was checked
against `gh` 2.92.0's help.

## What was taken, changed and why

| Part | From | Taken and changed |
|---|---|---|
| The shape: what waits first, then what happened, then each call | 1 (ketchup), 2 (brief decision 1) | Kept ketchup's order, its test for what counts as a call, keeping calls raised before the person's last message, "unknown" for missing facts, the word guides and giving every item in full. Kept under 100 words for what happened; raised ketchup's about 30 words per item to about 60 per call, because each call here also carries the reviewers' findings and the ready-or-not line (the example in this item's PR came to about 70). Ketchup scopes to "this chat"; catch-up also gathers other sessions' reports, because `orchestrate` reports on work done in fresh sessions. |
| The voice | 1 (bro, and ketchup's voice paragraph) | Kept: plain words, short sentences, what changed for the person rather than how. Ketchup leaves commands out; brief decision 2 puts them back, so the rule became "hashes, paths and counts only when the person needs one to act". |
| Visuals | 1 (ketchup) | Dropped. Ketchup is written for Cursor, which renders screenshots and diagrams inline; Claude Code and Codex run in a terminal, where they don't render. |
| Commands and the gated line | 2 (decision 2), 3, 5 (`feedback_gated_approve_merge.md`) | New in catch-up. `SKILL.md` says when the line may merge; `gated-line.md` gives the generic form, `<approval> \| grep -Fx '<success line>' && <judge check> && <merge>`, with the reason plain `&&` fails, and what to do after the line stops. That detail moved beside `SKILL.md` in round 4, because only reports with an approval and a merge need it (convention 2). Mark chose on jig #10 (2026-12-13, option C) to match the success line exactly and to check the merge judge's verdict in the same line. Round 2's review on jig #10 hardened it: the whole line is matched (`grep -Fx`, or `grep -Ex` where parts vary), since a prefix passes a longer ID or a line with no decision; the judge check reads the hand-off the report names and stops if a newer one has arrived; and it stops whenever it can't read a verdict, since `jq` given no input exits 0. The original fid example came from the orchestrator's tested form in the note; `--reason` keeps single quotes, like the other fid commands. See the v0.1.3 update below for the shared line. Added "`grep` reads only standard output" after checking that `fid approve` prompts on standard error. |
| Facts-only reasons | 2 (decision 3), 3, 5 (`feedback_draft_reasons_facts_only.md`) | Kept: facts only, and any doubt asked on a separate line. Dropped the note's rule about filing work from inference, which belongs to `orchestrate` and `retro`. |
| The design call, in `design-call.md` | 2 (decision 4), 5 (mechanism first, chunk decisions, no question tool) | Mechanism first, labelled information and decision parts, lettered options inline with full examples, the pick marked ideal or today's behaviour, one call per message with the others named. Moved beside `SKILL.md`, because only some reports carry a design call (convention 2). The running decisions file stays with `grill` and `orchestrate`. |
| Minor calls | 2 (decision 5), 5 (`feedback_settle_minor_questions.md`) | Generalised the note's fid-specific list (ADR status flips, lane raises) into names, statuses, restated wording and what the project's rules decide. Kept its list of what still goes to the person, and added approvals, merges, waivers and check changes from convention 9. |
| Disagreements first, and what the person's read catches | 2 (decision 6), 5 (`user_review_strengths.md`) | Kept. A sealed judge can't be reported before the approval, so, by Mark's decision on jig #10 (brief decision 6 as amended), the gated line checks its verdict and stops before merging when it disagrees; the next message gives the judge's view. The note's "check the judge's reveal straight away" became reading it from `fid show --json`, by the hand-off the report names, in "With fid". |
| Claims, dates and the final check | 2 (decision 7), 5 (`feedback_date_format.md`) | Kept: observed claims only, failures as failures, "not checked" for anything not run, YYYY-MM-DD. |
| Ready or not | 5 (`feedback_say_ready_to_merge.md`), the orchestrator's addendum to the brief | Kept the two exact endings for every status line about an open PR the person merges, in the note's words. |
| With fid | 2 (the brief's "With fid"), 4 | `fid status`'s NEEDS YOU block as the starting list, fid IDs (naming the hand-off each approval is for), and the person's commands with their actor and a facts-only reason. Beside the gated line, the person is told to type the task ID only if fid's prompt shows the reported hand-off, because `fid approve` has no flag to bind it to one. Flags and output were checked against source 4, not copied from the notes. Added `fid answer` for a design call that settles a parked question, with `--` before the task, because `fid answer <task> '--help'` prints help and records nothing, and with the chosen option written out in full, so the builder can read it without the report. |

The ketchup and bro adaptations keep their MIT notice below. The notes in
source 5 are Mark's; their rules were reworded for any person and project.

In v0.1.3, [orchestrate](../orchestrate/SOURCES.md) takes over writing the
fid gated line. Its helper rechecks readiness and the reported hand-off
after approval. Its project judge setting also covers projects without a
judge, while a recorded current round still gates the merge. See the
`orch-helper` brief and rounds 1–2 on jig #29. Round 2 uses the round's
`sealed` field and calls for the generic gated line in projects using
squash or rebase merges, since the helper uses a merge commit.

## Use

- 2026-12-13: the author wrote one example report for an invented project
  by the skill's rules; it is in this item's PR description. That is an
  author trial, not a real project task.
- No real project task yet. Record the first report it shapes on a real
  task (for example, in kauri), as decision 9 of source 3 requires before
  rollout beyond kauri.

## Notice

```text
MIT License

Copyright (c) 2026 Lauren Tan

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
