# maintain-verify: sources

## Sources

| # | Source | Commit | Licence |
|---|---|---|---|
| 1 | jig: `AGENTS.md`, `docs/plan/v0.1.0.md`, `docs/briefs/maintain-verify.md` | `7f7ba3e310dd8c89e35869776b1321dda56bee4b` | MIT; see [LICENSE](../../LICENSE) |
| 2 | fid: `docs/reset/2026-12-13-jig-skills-review.md`, decision 5 and Mark's change to its minor item 4 | `226f8f495b818038d9528c1e3423fde2f4fb74e0` | MIT, Mark Bell; fid's `LICENSE` |
| 3 | pstack: `external/cursor-plugins/pstack/skills/maintain-verification-skill/SKILL.md`; `create-verification-skill/SKILL.md` and its `references/feature-map-example/{README,create-note,search}.md` | `c6a1d764ee9eb0308ee099e17c04e566c76128b9` | MIT, Lauren Tan; checked `pstack/LICENSE`; notice below |
| 4 | jig: `skills/create-verify/SKILL.md`, `SOURCES.md`, `agents/openai.yaml` and `recipes/{cli,service,web,gui}.md` | `7f7ba3e310dd8c89e35869776b1321dda56bee4b` | MIT; the generator's own `SOURCES.md` records its upstream derivations |
| 5 | fid: `cmd/fid/{issue,issue_create,accept}.go` and `docs/specs/06_DESIGN_PLAN_CLI.md`, accepted work section | `226f8f495b818038d9528c1e3423fde2f4fb74e0` | MIT, Mark Bell; fid's `LICENSE` |

Read on 2026-12-14. `external/` means the documented checkout at
`/home/mark/projects/external`; fid is at `/home/mark/projects/fid`.
The cited files were clean at these checkout commits.

## What was taken, changed and why

| Part | From | Taken, changed and why |
|---|---|---|
| Job, invocation and edit boundary | 1, 2, 4 | Kept upkeep separate from generation, checks and product repair. Used jig's canonical `.agents/skills/` location, with link resolution so the Claude alias is not a second candidate. Set both named-only controls and used file pointers for kit handoffs. |
| Index and source pass | 2, 3, 4 | Adapted index hygiene, per-feature summaries, drift spot-checks and recipes. Bounded the omission search to changes since the map last changed. Replaced unconditional concurrent subagents with fresh read-only sessions only when supported and requested by the person; otherwise reads are sequential. Confirmed omissions get draft feature files and index entries using create-verify's feature-map step, then join source and live coverage and need journey proof before shipment. |
| Live pass | 3, 4 | Kept live coverage even when source looks clean, app-owned launch models, Doctor before driving, evidence checked after every cleanup and teardown after the final repair proof. Pointed to create-verify for shared-state permission, evidence and helper requirements rather than copying them. The live step ends on recorded results for every feature and entry point; final teardown starts ship-or-stop after repairs. |
| Failure handling | 3 | Moved conditional recovery into `recovery.md`, read when Doctor or a drive fails, something looks wrong, or a prerequisite prevents coverage. Kept failed-attempt cleanup, Doctor after failure, reset for a stuck UI, and one retry after repairing Doctor drift, restarting only what the fix invalidates. Kept pstack's unreachable-feature rule as covered-unreachable: the attempted route and exact prerequisite count as coverage, listed first in the report and never called passed. Tool, access and Doctor failures stay blocked. Cleanup failures name remaining handles and a teardown command. |
| Triage and outcomes | 1, 2, 3 | Kept map drift, harness gaps and product regressions separate. Corrections require source and live evidence; changed and newly mapped journeys need proof before shipment. Unclear intent goes to the person while the expectation stays intact; ending before an answer blocks the pass. Clean means no corrections to ship, not a claim that observed product behaviour passed. Changed yields one PR; incomplete coverage or unsafe shipment is blocked with no PR. |
| Optional fid tasks | 1, 5 | Kept regression tasks in one removable `With fid` section. Agent-created tasks wait for the person's acceptance; the report and any PR name their IDs and give the person the filled-in acceptance command. No fid task is created by this authoring item. |
| Example walkthrough | 3 | Used the Notes feature index and its create/search recipes for the PR's illustrative pass, including the missing exact `n` shortcut action and the search seed's body-text prerequisite. No fictional Notes app or `control-notes` helper is bundled or claimed run. |

## Use

- 2026-12-14: author walked through the two-feature pstack Notes example in
  this item's PR description. This was a source-based illustration, not a
  live maintenance pass or independent review.
- No real project task yet. Record the first kauri maintenance task, the
  drift or regression found, coverage and retained evidence here after it
  runs, before rollout beyond kauri (skills review decision 9).

## Notice

The pstack adaptation retains its MIT notice:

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
