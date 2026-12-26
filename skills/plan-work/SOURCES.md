# plan-work: sources

## Sources

| # | Source | Commit | Licence |
|---|---|---|---|
| 1 | jig: `AGENTS.md`, `docs/plan/v0.1.0.md`, `docs/briefs/plan-work.md`; sibling `grill`, `build` and `create-verify` skills | `7f7ba3e310dd8c89e35869776b1321dda56bee4b` | MIT; see [LICENSE](../../LICENSE) |
| 2 | fid: `docs/reset/2026-12-13-jig-skills-review.md`, decision 4; `docs/briefs/{README,FID-7f7dec,FID-4af2a7}.md`; `.fid.toml`; `docs/specs/04_TRD_CONFIG.md`, committed default-branch policy and lane floors; `docs/specs/06_DESIGN_PLAN_CLI.md`, epic validation and approval commands | `226f8f495b818038d9528c1e3423fde2f4fb74e0` | MIT; fid's `LICENSE` |
| 3 | Matt Pocock, `mattpocock/skills`: `skills/engineering/{to-spec,to-tickets,wayfinder}/SKILL.md` | `8497ce434abe59d36dc159ef47d46b4f84912c4f` | MIT, Matt Pocock; notice below |
| 4 | Addy Osmani, `addyosmani/agent-skills`: `skills/planning-and-task-breakdown/SKILL.md` | `57d90c8b288b6d87787e6451f24af6e095ef4488` | MIT, Addy Osmani; notice below |
| 5 | Jesse Vincent, `obra/superpowers`: `skills/writing-plans/SKILL.md` | `522986dabe61efd8bee711a6ffe30df679cf6195` | MIT, Jesse Vincent; notice below |
| 6 | Lauren Tan, pstack in `cursor/plugins`: `pstack/skills/principle-{sequence-verifiable-units,migrate-callers-then-delete-legacy-apis}/SKILL.md` | `c6a1d764ee9eb0308ee099e17c04e566c76128b9` | MIT, Lauren Tan; `pstack/LICENSE`, notice below |
| 7 | V1: `project-docs/skills/{task-pack,validation-contract}/SKILL.md` | `8fdd7d22c80ec508646ce53d0fae112f5b9216a2` | MIT; V1's `LICENSE`; these skills have no separate notice in `THIRD_PARTY_NOTICES.md` |
| 8 | Orchestrator's `file-pretrial-epics.sh`, the local filing example named in the brief | Unversioned; SHA-256 `8465ce48d512f3ff7345e6c307e9e3cc88dfa0b8ed9dc4ef7a5d23b32a2470de` | No licence stated; consulted only, no script text or code copied |
| 9 | jig: `docs/briefs/kauri-fixes.md`, recording kauri's Phase 0R report and Mark's decisions of 2026-12-18 | `eed61de1c8c48f850e3dd8df839f936535a8f621` | MIT; jig's root `LICENSE` |
| 10 | fid: `docs/reset/2026-10-31-reset-decisions.md`, Work model and item 8 of What `done` requires | `b9d41d8963af28724a5c1cd00a3ca214e67b4502` | MIT; fid's root `LICENSE` |
| 11 | jig: `docs/briefs/one-home.md`, recording Mark's decision of 2026-12-26; `AGENTS.md`, existing `plan-work`, `build`, `orchestrate`, `catch-up` and `review-*` skills | `a2da575d43e78507e06f55485583783e49253704` | MIT; jig's root `LICENSE` |
| 12 | fid: `docs/specs/06_DESIGN_PLAN_CLI.md`, typed links, and local CLI help for issue creation, links, criteria, validations and epic approval | `ee1f050eb5e9e6721c3bb3f4616ec56300406aa3` (spec); `f59deab8db32` (CLI revision) | MIT; fid's root `LICENSE` |
| 13 | jig: `docs/briefs/plan-sizing.md`, recording Kauri's and fid's review-round figures, two reviews of the proposal and Mark's decision of 2026-12-27 | this change | MIT; jig's root `LICENSE` |

Read on 2026-12-14. `external/` means the documented checkout at
`/home/mark/projects/external`: `mattpocock-skills`, `osmani-agent-skills`,
`superpowers` and `cursor-plugins`. fid is `/home/mark/projects/fid`;
V1 is `/home/mark/projects/agentic-coding-project-starter-kit`. The cited
versioned files were clean. The filing example is outside git, so its hash
identifies the bytes read; it has no source commit to report.

## What was taken, changed and why

| Part | From | Taken and changed |
|---|---|---|
| Job, invocation and brief shapes | 1, 2 | Kept an epic brief for every epic, selective task briefs, the planning checklist, person approval and briefs on `main` before building. Kept fid in one removable section. Used file pointers for named-only sibling skills; left automatic invocation enabled. Moved brief fields to `briefs.md` so the entry point stays short. |
| Synthesis and scope | 3 (`to-spec`) | Kept synthesis of the understood goal, recorded decisions, test planning and explicit exclusions. Replaced the extensive user-story template and tracker dependency with the decided epic shape and local files. Left interviews to `grill`. |
| Slicing and refactoring | 3 (`to-tickets`), 4, 5 | Kept small deliverables, explicit blockers, likely paths, verifiable boundaries and enabling refactoring first. Replaced fixed file counts, repeated checkpoints, code-filled plans and execution-method selection with one builder session and one PR per task. Task briefs carry only the design criteria cannot express. |
| Unclear work | 3 (`wayfinder`) | Kept decision tasks and an index linking recorded answers. Every decision task goes through `grill` before build tasks exist. Dropped tracker labels, research dispatch, prototypes and execution overrides: this skill plans and hands over. |
| Verifiable sequence and renames | 3 (`to-tickets`), 6 | Kept independently checked units and staged wide renames: add the new form, migrate callers, delete the old form after migration. The brief's staged sequence takes precedence over pstack's coordinated single-wave emphasis. Dropped upstream's integration-branch exception so each planned slice can pass the project's checks. |
| Task handoff and validations | 2, 7 | Kept risk justified by paths, read-first lists, explicit design, criteria, behaviour-to-test mappings and bounded scope. Kept observable epic assertions, both sides of conditions, a checker, pass result and retained evidence. Replaced V1's phase contracts, mandatory task packs and fixed template paths with epic validations and selective briefs; `build` owns test quality. Docs promises use document checks or comparison recipes. |
| Filing with fid | 2, 8 | Learned the epic/task/criterion filing order, lane and sequence fields, spec links, returned IDs and retry keys from the local example. Wrote guidance from fid's documented commands and confirmed current flags using `--help`; copied no script implementation. Added epic validations and handed approval to the person. Human verifiers use project-relative recipes; lane floors and named check verifiers use the committed default-branch policy. Included Assured check-definition paths and Standard unmatched ordinary paths from the config spec. |
| Docs-only lanes (v0.1.1) | 9, 10, read 2026-12-18; the fid file was clean; clarified by Astra's reconciled fix-round review supplied the same day | A docs-only task with a configured Routine floor gets no code review. Raise it to Standard at filing when specs, security or quality rules, or runbooks change what the project does, so fid schedules a review against the brief. A higher floor stands. Mark permits raising a lane; only the person lowers it. This addresses kauri's extra reviews around the loop while preserving higher path floors. |
| One home for plan fields | 11, 12, read 2026-12-26 | Put task fields and epic validations in the tracker to avoid drift. Make epic briefs optional with a tracker, using the same full template when there is none. Retire completed briefs in later docs changes. Keep the approval and brief-merge gates. Confirm the fid filing commands from local help and the link relation from the spec. Make brief reading and prompt contents conditional in `build` and `orchestrate` so a task without a brief can still be built and reviewed. |
| Shaping slices by outcome (v0.1.3) | 13, read 2026-12-27 | "Small" had no test behind it. Added one based on whether outcomes can be built, tested and merged independently, plus named failures, one owner for shared rules, checks where slices join and the merge count at hand-over. Still no line, file or criteria counts: the brief gives the evidence for that. Projects may set their own. |

Author tooling: used the installed `skill-creator` guidance for progressive
disclosure and its frontmatter validator. It supplied no redistributed
template or script. No dependency or executable helper is added here.

## Use

- 2026-12-14: author walkthrough for the invented `sprig list --done`
  feature in this item's PR description. This is an illustration, not a
  live project plan, independent trial or approval.
- No real project task yet. Record the first kauri planning task, its epic
  brief, the validations it led to and what it showed before rollout beyond
  kauri, as the skills review's decision 9 requires.
- 2026-12-18: source 9 records kauri's Routine-review friction that led to
  this lane guidance. This is evidence for the change, not a live trial of
  the revised planning skill.
- 2026-12-26: author walkthrough of the invented `sprig list --done` plan
  with and without a tracker, including an optional shared-design brief.
  The tracked plan keeps its task fields and epic validation on the tracker;
  the untracked plan keeps the full brief. No live project trial.
- 2026-12-25: Kauri's Phase 1A, the first real project plan, made with
  v0.1.1's wording: 18 tasks and 87 criteria. Its larger code tasks then
  needed many fix rounds. Source 13 has the figures and what changed here.
- 2026-12-27: the outcome test was used to regroup Phase 1A's nine unstarted
  larger tasks, in Kauri's draft PR #45. None has been built yet, so this
  shows the wording can be applied, not that it reduces rework.

## Notices

The following sources use the MIT terms reproduced below:

- Matt Pocock: Copyright (c) 2026 Matt Pocock.
- Addy Osmani: Copyright (c) 2025 Addy Osmani.
- Jesse Vincent: Copyright (c) 2025 Jesse Vincent.
- pstack: Copyright (c) 2026 Lauren Tan.

```text
MIT License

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
