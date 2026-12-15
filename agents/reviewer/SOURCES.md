# Reviewer agent: sources

Every piece of the kit records where it came from, its licence, and what was
changed and why (fid decisions record, D14). The three review profiles have
their own `SOURCES.md` in `skills/review-code/`,
`skills/review-test-adequacy/` and `skills/review-skill/`.

## Sources

| # | Source | Version | Licence |
|---|---|---|---|
| 1 | V1 QA Reviewer prompt: `fid/project-docs/agents/qa-reviewer.md` in `mbell-nzl/v1-workflow-archive` | fid tag `v1-workflow-final` | MIT, Mark Bell (fid) |
| 2 | Addy Osmani, [agent-skills](https://github.com/addyosmani/agent-skills): `skills/code-review-and-quality/SKILL.md` and `agents/code-reviewer.md` | [`8bfcc1f`](https://github.com/addyosmani/agent-skills/tree/8bfcc1f9916f2eea55494d8c1fa7f4bde867dd9e), 31 October 2026 | MIT, Addy Osmani (notice below) |

Mark approved reading source 1 and nothing else from the V1 archive.

## What came from where

| Part of `AGENT.md` | From | Changed, and why |
|---|---|---|
| Never write code; rerun at least one required check; compare the reported commands with the required ones; check claims against the commits and diff | 1, Hard Rules | Kept the rules and dropped the V1 machinery: review windows, `review-M.md` files, committing the review, the Phase Runner, TL-Lite and escalation IDs. The reviewer returns its review as its final message and the launcher posts it, because reset findings go in PR comments until `fid review` exists (fid `RESET.md`). |
| **needs Mark** | 1, Blocker Candidates | Seven blocker categories became one major finding marked **needs Mark**, keyed to the project's `AGENTS.md` list of what to stop and ask about. The V1 categories assumed phases and a Tech Lead. |
| Severity labels and verdict | 1 (PASS, REPAIR, BLOCK; Must-fix, Improvement) and 2 (Critical, Required, Optional, Nit) | Three labels, each naming one action: major (blocks merge), minor (fix or answer), nit (optional). Mark chose this on 2 November 2026 over source 2's four labels, which give four names to two actions. The words match fid's finding severities, and fid's `done` will refuse open major findings (`RESET.md`, task 2.1). CHANGES if and only if a major finding exists. |
| Statuses in a later round | 1 (RESOLVED, STILL OPEN, PROTECTED BLOCKER CANDIDATE) | Added **answered** and **not accepted**, because the author may answer a finding with a reason instead of fixing it (fid `AGENTS.md`, step 7). Only a later independent review settles a finding, as in fid's glossary entry for Review Finding. |
| Base major findings on evidence; numbers are signals; lead with what matters; don't soften real defects | 2, Categorize Findings and Honesty in Review; fid `RESET.md` | Merged into one section. |
| Output shape | 1, Output Format; 2, Review Output Template | One short template with the claim, ranked findings and the verification run. Reviewer model and effort are recorded so posted reviews can be compared later. |
| Dropped from 1 | 1 | The `qa-evidence` skill and V1 workflow references (retired with V1), polish and parity mode, and the Codex long-running command protocol. Its principle stays in one line: a command passed only if you saw it finish with exit status 0. |
| Dropped from 2 | 2 | Review speed, disagreement handling between people, change-description style, the multi-model pattern (the process already is one), and "always include something done well" (reset reviews ask for no praise). |

## Installed profile paths

The install item (2026-12-14) changed Load step 2 to distinguish installed
profiles in `.agents/skills/` from profiles in a jig checkout's `skills/`.
This follows the orchestrator's install addendum; provenance and the agent
format references are in jig's root [SOURCES.md](../../SOURCES.md).

## Notice

```text
MIT License

Copyright (c) 2025 Addy Osmani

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
