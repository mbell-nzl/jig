# setup-checks: sources

## Sources

| # | Source | Commit | Licence |
|---|---|---|---|
| 1 | jig: `AGENTS.md`, `docs/plan/v0.1.0.md`, `docs/briefs/setup-checks.md` | `7f7ba3e310dd8c89e35869776b1321dda56bee4b` | MIT; see [LICENSE](../../LICENSE) |
| 2 | fid: `docs/reset/2026-12-13-jig-skills-review.md`, decisions 1 and 5 | `226f8f495b818038d9528c1e3423fde2f4fb74e0` | MIT; see fid's `LICENSE` |
| 3 | Addy Osmani: `external/osmani-agent-skills/skills/constraint-driven-development/SKILL.md` | `57d90c8b288b6d87787e6451f24af6e095ef4488` | MIT; checked the checkout's `LICENSE`, notice below |
| 4 | fid: `.fid.toml`, `Makefile`, `.github/workflows/ci.yml`, `docs/specs/04_TRD_CONFIG.md` section 2.1, `docs/specs/06_DESIGN_PLAN_CLI.md` hand-off, review admission and `done` | `226f8f495b818038d9528c1e3423fde2f4fb74e0` | MIT; see fid's `LICENSE` |
| 5 | jig: `skills/create-verify/SKILL.md` | `7f7ba3e310dd8c89e35869776b1321dda56bee4b` | MIT; see [LICENSE](../../LICENSE) |
| 6 | GitHub: [branch protection API](https://docs.github.com/en/rest/branches/branch-protection#add-status-check-contexts), [create protection](https://docs.github.com/en/rest/branches/branch-protection#update-branch-protection), [active branch rules](https://docs.github.com/en/rest/repos/rules#get-rules-for-a-branch), [repository rulesets](https://docs.github.com/en/rest/repos/rules#get-all-repository-rulesets), [organisation ruleset details](https://docs.github.com/en/rest/orgs/rules#get-an-organization-repository-ruleset), [protected-branch availability](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches), [ruleset availability](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets) and [`gh api`](https://cli.github.com/manual/gh_api) | Live documentation, read 2026-12-14; no commit | Docs: [CC BY 4.0](https://github.com/github/docs/blob/main/LICENSE); CLI manual: [MIT](https://github.com/cli/cli/blob/trunk/LICENSE). Reference only; no prose or code copied |

`external/` means `/home/mark/projects/external`; fid is at
`/home/mark/projects/fid`. These source paths were clean at the cited
checkout commits when read on 2026-12-14. The current `AGENTS.md` governs
invocation where the older plan differs.

## What was taken, changed and why

| Part | From | Taken, changed and why |
|---|---|---|
| Scope and invocation | 1, 2 | One named-only skill sets the quality bar at startup and after a new surface. Both harness policies disable implicit invocation. The core works with git, the project's commands and the harness; all fid instructions are in a removable section. |
| Detect and agree | 3 | Kept repository discovery before questions and four questions with defaults: dimensions, blocking, numbers and local runtime. Inventory current skips and xfails; propose each as a scoped exception with a reason or as a fix. Ask only unresolved choices. Defaults remain proposals until the person agrees; no unattended floor or automatic adoption of thresholds. Replaced universal tool lists with the project's existing commands and tools fitted to its surfaces. |
| Written bar | 1, 2, 3 | Replaced `CONSTRAINTS.md` with one row per dimension in `docs/quality-bar.md`, linked from the project's `AGENTS.md`. Each row records the rule, number where applicable, reason, command, status and timing. Check configuration implements that record; other docs point to it. Performance budgets are recorded without installing performance checks, as the brief requires. |
| Wiring and proof | 3, 4 | Kept repeatable project commands and separate fast/full placement. CI uses the same commands and prerequisites. Require clean and failing controls (including a runtime skip despite a zero test-runner exit), tool-error failure and both sides of thresholds for new or changed gates. Undo each trial exactly and compare status and diff with their pre-trial state; unrun CI remains explicit. No upstream scripts or tool configurations are bundled. |
| Guarding and ratchets | 1, 2, 3 | Kept checks for suppressions, skips and lowered thresholds. Test checks inspect outcomes as well as exit codes. Adapted Osmani's Exceptions table into a list in `docs/quality-bar.md`, read by guards and test checks and scoped by rule and path or test ID, with reason and the person's approval; edits need approval as definition inputs. Review gaps are recorded below the quality-bar table. Comparisons use the same agreed base locally and in CI and fail if unavailable. Suggested numbers hold today's measured baseline. Unlike upstream's silent tightening, every definition change, including a ratchet update, needs the person's approval. The skill writes that rule into the project's `AGENTS.md`. |
| Repeatable app journeys | 1, 2, 5 | Connect only proven journeys on isolated state needing no per-run permission to noninteractive checks, retaining evidence and cleanup. A proven shared-state journey that asks before each run stays out, with its row pending and the reason. Missing verify skills route to the sibling file; this skill does not reproduce the generator or its testing rules. |
| Person's steps | 1, 3, 4, 6 | Hand over repository-specific commands; the person performs every settings write. GitHub-only inspection and settings detail lives in `github-actions.md`, read when Actions jobs should become required. Inspect protection, active branch rules (including organisation rules and ruleset IDs), paginated repository/parent rulesets and applicable details at their source. Check repository and branch scope. Use the additive status-context endpoint for existing branch-protection checks; preserve other settings when extending a ruleset. For rulesets covering other repositories, use a repository-specific addition or leave the change pending. If protection is absent and the plan supports it, agree settings and provide the creation command. A plan-restriction 403 instead gets no settings command: record reliance on the person's pre-merge CI check in the bar and offer a plan upgrade or public repository. |
| Optional fid mapping | 1, 2, 4 | Use the current policy keys: argv `run`, positive `timeout`, `defined_by`, lane `checks` and lane-raising Assured paths. Explicitly avoid `lanes.standard.paths`. Keep the task runner, scripts, tool configuration and quality bar in `defined_by`; agree and configure `[review] test_adequacy` before hand-off, preserving existing test paths or reporting an unresolved list pending. Matching changes need test-adequacy review after hand-off, before done, without raising every test edit to Assured. Preserve unrelated policy and mark activation pending until the approved change reaches the fetched default branch. State the cited CLI spec's `done` rule directly: fid does not block a merge; `fid done` completes a task only once the merged commit has green CI. Missing or pending CI keeps the task in review. When GitHub cannot require jobs, record both the person's pre-merge CI check and fid's completion gate in the bar. The worked Go setup informs the mapping, without exporting its project-specific lanes or test runner. |

## Use

- 2026-12-14: author traced the skill into an illustrative small Python CLI
  in this item's PR description, including `quality-bar.md`, the project's
  `AGENTS.md` rule and `.fid.toml` checks and lanes. The example is not a
  real app run or evidence that its commands pass.
- 2026-12-14: round 3 review feedback reports plan-restriction 403s during
  the first uses on kauri and jig. This informed the unavailable-plan path;
  this fix session did not run either setup or change repository settings.
  Record agreed dimensions, proven checks, remaining person steps and
  evidence from those setup runs when available.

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
