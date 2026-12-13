# create-verify: sources

## Sources

| # | Source | Commit | Licence |
|---|---|---|---|
| 1 | jig: `AGENTS.md`, `docs/plan/v0.1.0.md`, `docs/briefs/create-verify.md`, `docs/briefs/maintain-verify.md`, `docs/briefs/setup-checks.md` | `f01a16c3b6eb29c549ae25afbb37b8af5a2a8fd4` | MIT; see [LICENSE](../../LICENSE) |
| 2 | fid: `docs/reset/2026-12-13-jig-skills-review.md`, decisions 1, 5 and 10 | `226f8f495b818038d9528c1e3423fde2f4fb74e0` | MIT; Mark Bell |
| 3 | pstack: `external/cursor-plugins/pstack/skills/create-verification-skill/SKILL.md` and `references/feature-map-example/` | `c6a1d764ee9eb0308ee099e17c04e566c76128b9` | MIT; Lauren Tan; checked `pstack/LICENSE`, notice below |
| 4 | Anthropic: `external/anthropic-skills/skills/webapp-testing/`, including its examples and `scripts/with_server.py` | `c82f95bc9d46711013adb11f692bcd915f559ce0` | Apache-2.0; Anthropic, PBC; checked this skill's own `LICENSE.txt` |
| 5 | [Mark's decision, PR #8's reconciled round-2 findings](https://github.com/mbell-nzl/jig/pull/8#issuecomment-7669953345), 2026-12-13 | PR comment; no source commit | Not applicable; project decision |

`external/` means `/home/mark/projects/external`; fid is at
`/home/mark/projects/fid`. The cited source paths were clean at these
checkout commits when read on 2026-12-13.

## What was taken, changed and why

| Part | From | Taken, changed and why |
|---|---|---|
| Scope, layout and invocation | 1, 2, 5 | Kept verification separate from quality-bar setup and map maintenance. Used jig's canonical `.agents/skills/` folder and relative `.claude/skills/` link. Convention 4 still governs kit skills; create-verify stays named-only in Claude Code and Codex. By Mark's decision, generated verify skills may trigger on their own when any agent, including a builder, checks a change in the running app. Their app-specific one-line descriptions say when to use them and when not to; they omit both disable-model-invocation and agents/openai.yaml. Handoffs point to the sibling skill files for an agent to read. |
| Core workflow | 3 | Adapted repo interview, six operating sections, seed map and live proof. Split surface details into four recipes so the core need not carry every driver. Kept cleanup after every failed attempt and repair/rerun for generated-skill errors. Narrowed pstack's "fix what fails" to repairs of the generated skill: missing tools, access or product bugs leave a reported draft rather than expanding this job into product repairs. Require the observed end state to match the feature before calling it proven. |
| Evidence and run handles | 3 | Kept action/result evidence, a second read-only view for mutations and stored side effects, and observation of what dry runs skip. Read-only journeys compare observed output with the expected result. Added one core rule for masking secrets in all artifacts, including failed runs and recordings, with recipe pointers. Require evidence in a git-ignored path or outside the checkout so later work does not commit it. Commands work in fresh shells with explicit run handles; helpers reject empty handles so cleanup cannot target the current directory by accident. |
| Feature map | 3 | Retained the index, per-feature files, four headings, preconditions, entry points and action/result pairs. Added an explicit final observable state and an index of seed omissions so partial coverage stays visible. The example Notes commands and fictional control helper are not shipped. |
| Terminal and service recipes | 3 | Expanded build-once terminal sessions, instance identity, usable readiness, data isolation and retained artifacts into surface-specific guidance. Added merged-stream labeling and HTTP status handling so a logger or HTTP client cannot conceal failure. |
| Browser recipe | 3, 4 | Consulted Anthropic's rendered-page inspection, browser actions, screenshot/log capture and lifecycle examples. Wrote new prose; copied no Anthropic text or code. Preferred existing project or harness tools instead of requiring Python Playwright. Replaced network-idle and port-only readiness with app-state checks; kept bounded waits and export before teardown. Doctor checks the journey's expected authentication state, including anonymous access. No upstream helper is bundled. |
| GUI recipe | 1, 2, 3 | Kept accessibility APIs, framework drivers and computer use as alternatives; added target identity and device artifact export. Marked unproven at the start rather than implying a project has exercised it. |
| Optional fid mapping | 1, 2 | Put epic-validation guidance after handover as an offer to the person in one removable `With fid` section. Check-backed journeys depend on the later setup-checks step; a person's pass uses the feature file. No fid state is required to generate or prove the app skill. |

## Use

- 2026-12-13: author traced the generator into an illustrative small CLI
  outline in this item's PR description. No real app was run, and no
  generated skill is claimed proven by that outline.
- No real project task yet. kauri's setup in RESET 3.4 is the first planned
  use. Record the task, surfaces, proven journey and retained evidence here
  after that run. The GUI recipe stays unproven until a real project uses it.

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
