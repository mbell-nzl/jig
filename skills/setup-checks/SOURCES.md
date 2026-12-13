# setup-checks: sources

## Sources

| # | Source | Commit | Licence |
|---|---|---|---|
| 1 | jig: `AGENTS.md`, `docs/plan/v0.1.0.md`, `docs/briefs/setup-checks.md` | `7f7ba3e310dd8c89e35869776b1321dda56bee4b` | MIT; see [LICENSE](../../LICENSE) |
| 2 | fid: `docs/reset/2026-12-13-jig-skills-review.md`, decisions 1 and 5 | `226f8f495b818038d9528c1e3423fde2f4fb74e0` | MIT; see fid's `LICENSE` |
| 3 | Addy Osmani: `external/osmani-agent-skills/skills/constraint-driven-development/SKILL.md` | `57d90c8b288b6d87787e6451f24af6e095ef4488` | MIT; checked the checkout's `LICENSE`, notice below |
| 4 | fid: `.fid.toml`, `Makefile`, `.github/workflows/ci.yml`, `docs/specs/04_TRD_CONFIG.md` section 2.1 | `226f8f495b818038d9528c1e3423fde2f4fb74e0` | MIT; see fid's `LICENSE` |
| 5 | jig: `skills/create-verify/SKILL.md` | `7f7ba3e310dd8c89e35869776b1321dda56bee4b` | MIT; see [LICENSE](../../LICENSE) |

`external/` means `/home/mark/projects/external`; fid is at
`/home/mark/projects/fid`. These source paths were clean at the cited
checkout commits when read on 2026-12-14. The current `AGENTS.md` governs
invocation where the older plan differs.

## What was taken, changed and why

| Part | From | Taken, changed and why |
|---|---|---|
| Scope and invocation | 1, 2 | One named-only skill sets the quality bar at startup and after a new surface. Both harness policies disable implicit invocation. The core works with git, the project's commands and the harness; all fid instructions are in a removable section. |
| Detect and agree | 3 | Kept repository discovery before questions and four questions with defaults: dimensions, blocking, numbers and local runtime. Ask only unresolved choices. Defaults remain proposals until the person agrees; no unattended floor or automatic adoption of thresholds. Replaced universal tool lists with the project's existing commands and tools fitted to its surfaces. |
| Written bar | 1, 2, 3 | Replaced `CONSTRAINTS.md` with one row per dimension in `docs/quality-bar.md`, linked from the project's `AGENTS.md`. Each row records the rule, number where applicable, reason, command, status and timing. Check configuration implements that record; other docs point to it. Performance budgets are recorded without installing performance checks, as the brief requires. |
| Wiring and proof | 3, 4 | Kept repeatable project commands and separate fast/full placement. CI uses the same commands and prerequisites. Require clean and failing controls, tool-error failure and both sides of thresholds for new or changed gates, rather than calling a report an enforcing check. Trials are restored, and unrun CI remains explicit. No upstream scripts or tool configurations are bundled. |
| Guarding and ratchets | 1, 2, 3 | Kept checks for suppressions, skips and lowered thresholds, with specific gaps left for review. Comparisons use the same agreed base locally and in CI and fail if unavailable. Suggested numbers hold today's measured baseline. Unlike upstream's silent tightening, every definition change, including a ratchet update, needs the person's approval. The skill writes that rule into the project's `AGENTS.md`. |
| Repeatable app journeys | 1, 2, 5 | Connect proven journeys to noninteractive check commands, retaining their isolation, evidence and cleanup. Missing verify skills route to the sibling file; this skill does not reproduce the generator or its testing rules. |
| Person's steps | 1, 3, 4 | Hand over repository-specific commands for settings such as required GitHub Actions jobs. The person performs those steps; the skill does not approve, waive or merge. |
| Optional fid mapping | 1, 2, 4 | Use the current policy keys: argv `run`, positive `timeout`, `defined_by`, lane `checks` and lane-raising Assured paths. Explicitly avoid `lanes.standard.paths`. Cover check-defining inputs, preserve unrelated policy and mark activation pending until the approved change reaches the fetched default branch. The worked Go setup informs the mapping, without exporting its project-specific lanes or test runner. |

## Use

- 2026-12-14: author traced the skill into an illustrative small Python CLI
  in this item's PR description, including `quality-bar.md`, the project's
  `AGENTS.md` rule and `.fid.toml` checks and lanes. The example is not a
  real app run or evidence that its commands pass.
- No real project task yet. Record the task, agreed dimensions, proven
  checks, remaining person steps and evidence after the first use. kauri's
  setup in RESET 3.4 is the first planned use.

## Notice

The Osmani adaptation retains its MIT notice:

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
