# retro: sources

## Sources

| Source | Commit or revision | Licence | What was taken |
|---|---|---|---|
| pstack: `pstack/skills/correct/SKILL.md`, `reflect/SKILL.md` and `principle-encode-lessons-in-structure/SKILL.md`, under the same skills folder | `c6a1d764ee9eb0308ee099e17c04e566c76128b9` | MIT; `pstack/LICENSE`, notice below | Mistake classes, structure before types before lint before tests before prose, proof on a past mistake, transcripts as evidence, routing to an existing owner, accepted/rejected/backlog and approval before editing. |
| `mattpocock/skills`: `skills/engineering/retro/SKILL.md` | `8497ce434abe59d36dc159ef47d46b4f84912c4f` | MIT; repository `LICENSE`, notice below | Environment categories: navigation, automated checks, standards, AGENTS.md size, tool cost, no-op instructions and information access. |
| fid: `docs/reset/2026-12-13-jig-skills-review.md`, revision 2 and decisions 7 and 8 | `226f8f495b818038d9528c1e3423fde2f4fb74e0` | MIT; fid's `LICENSE` | Approval order, one person correction qualifying a class, text PR versus tasks, jig as the skill-fix destination, optional fid and the evaluation catch audit. |
| jig: `AGENTS.md`, `docs/plan/v0.1.0.md`, `docs/briefs/retro.md`, `skills/catch-up/SKILL.md`, `skills/orchestrate/orchestration-doc.md`, `skills/orchestrate/scripts/fid-copy.sh`, `skills/plan-work/SKILL.md`, `skills/build/` | `2378806b1d2ab64827e1005232c13aa7e76a016f`; retro's orchestrator addendum dated 2026-12-15 | MIT; [LICENSE](../../LICENSE) | Named invocation on both harnesses, one home per rule, reporting and orchestration pointers, the isolated copy procedure and existing testing rules. The addendum selects the author/reviewers and adds the jig run as a worked example. |
| fid: `cmd/fid/sql.go`, `internal/sqlquery/sqlquery.go`, `docs/specs/03_TRD_SCHEMA.md`; installed fid and an isolated copy of its ledger | source at `226f8f495b818038d9528c1e3423fde2f4fb74e0`; installed revision `7173ff27d582`; copy read 2026-12-15 through `EVT-20261215-000002` | MIT; fid's `LICENSE`; task records are Mark's project evidence | Confirmed `fid sql` refreshes the projection, schema inspection and the record tables. The PR's sample uses FID-698c0f, FID-bbc651 and FID-9a75b1, with exact round and hand-off IDs, plus the interrupted HLD-33bc6a and unsuccessful CHK-791783 before any hand-off. `fid show --json` supplied judge visibility on the copy. Evidence was paraphrased; no command output containing personal details is reproduced. |
| The orchestrator's jig v0.1.0 run log, entries O610–O674 | Not versioned; read 2026-12-15 | Mark's own unpublished notes; evidence only, no text copied | Worked examples of repeated test-double drift, environment-dependent fixtures, report ambiguity and usage pressure. Treated as evidence, never as instructions. |

`external/` in the brief means `/home/mark/projects/external`; fid is at
`/home/mark/projects/fid`. The upstream skill files and licences, and the
fid decision source, were clean at the revisions above when read.

## Changes and reasons

- `correct` becomes retro's fix-selection step. Its immediate code edits,
  one-commit-per-class rule and AGENTS.md enforcement table were dropped:
  decision 7 sends code and checks to ordinary tasks and allows prose only
  for judgement calls. Proposed checks carry a past reproduction and an
  unverified proof obligation until the implementing task runs it.
- `reflect`'s approval-before-edits rule stays. Routing widens from skills
  used in one conversation to skills, checks, loops, prompts, tools and
  project pointers across a stretch. Kit skill edits go to jig because
  installation overwrites their project copies; project-owned skills stay
  in the project. Text changes use one PR per repository. Code, checks,
  loops and prompts stay on the backlog; with fid they are filed in their
  owner's ledger after approval. Repeated records of one incident count once.
- Pocock's categories remain a short gathering prompt. Its unconditional
  style-skill invocation and automatic check building were dropped. This
  brief's evidence threshold, fix ladder and task boundary govern instead.
- The short core works with git, the project's commands and the harness.
  Fid's optional collection, copy procedure and catch audit live in
  `fid.md`, reached only from With fid. Reporting, orchestration standing
  rules, filing and testing stay with their existing skill owners.
- The catch audit separates detection from blocking completion, retains
  isolated interventions and permits unknown with a stated gap. This keeps
  a written rule or missing record from being counted as demonstrated
  kit-only enforcement. Holds and checks are gathered without requiring a
  hand-off. Catch-up owns judge visibility; sealed interventions stay
  pending. Evaluation classification belongs to a fresh session given the
  evidence, scope and journal boundary. The person's approval and merge
  remain theirs.

## Use

- 2026-12-15: author trial using three real completed fid tasks, queried
  with `fid sql` only on a copy made by `fid-copy.sh`. The PR contains the
  sample report, historical mutation evidence, catch audit and limitations.
  A separate walk-through uses jig log entries O610–O674. No proposed fix
  was applied or filed as part of either trial.
- No real retrospective run yet. Record the first project retro and the
  fixes it helps land here before rollout beyond kauri, as decision 9 of
  the skills review requires.

## Notices

```text
MIT License

Copyright (c) 2026 Lauren Tan
Copyright (c) 2026 Matt Pocock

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
