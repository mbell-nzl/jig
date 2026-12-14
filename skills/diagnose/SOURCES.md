# diagnose: sources

## Sources

| # | Source | Commit | Licence |
|---|---|---|---|
| 1 | jig: `AGENTS.md`, `docs/plan/v0.1.0.md`, `docs/briefs/diagnose.md` and `skills/build/SKILL.md` | `7f7ba3e310dd8c89e35869776b1321dda56bee4b` | MIT, Mark Bell; see [LICENSE](../../LICENSE) |
| 2 | Mark's V1: `project-docs/skills/diagnose/SKILL.md` and `THIRD_PARTY_NOTICES.md` | `8fdd7d22c80ec508646ce53d0fae112f5b9216a2` | MIT, Mark Bell; the diagnose adaptation also credits Matt Pocock under MIT |
| 3 | Matt Pocock, `mattpocock-skills/skills/engineering/diagnosing-bugs/SKILL.md` and `scripts/hitl-loop.template.sh` | `8497ce434abe59d36dc159ef47d46b4f84912c4f` | MIT, Matt Pocock; checked the repository's `LICENSE` |
| 4 | Jesse Vincent, `superpowers/skills/systematic-debugging/`: `SKILL.md`, `root-cause-tracing.md`, `condition-based-waiting.md` and `find-polluter.sh` | `522986dabe61efd8bee711a6ffe30df679cf6195` | MIT, Jesse Vincent; checked the repository's `LICENSE` |
| 5 | Lauren Tan, `cursor-plugins/pstack/skills/principle-fix-root-causes/SKILL.md` and `principle-attack-the-premise/SKILL.md` | `c6a1d764ee9eb0308ee099e17c04e566c76128b9` | MIT, Lauren Tan; checked `pstack/LICENSE` |
| 6 | fid: `docs/reset/2026-12-13-jig-skills-review.md`, the map's "Debug" row and decisions 1, 2, 9 and 10 | `226f8f495b818038d9528c1e3423fde2f4fb74e0` | MIT, Mark Bell; checked the repository's `LICENSE` |

Read on 2026-12-14. The source checkouts were clean at these commits.
The external repositories are under `/home/mark/projects/external`; V1 is
at `/home/mark/projects/agentic-coding-project-starter-kit` and fid at
`/home/mark/projects/fid`, the checkout locations named in the brief.

## What was taken, changed and why

| Part | From | Taken, changed and why |
|---|---|---|
| Scope, invocation and shared rules | 1, 6 | Kept one bug as the job, automatic invocation for broken, failing, flaky or slow behaviour, and an explicit exclusion for new features. Pointed to build's file for task scope, testing and checks rather than copying those rules. Kept fid commands in one removable section. |
| Red loop before a theory | 1, 2, 3 | Kept expected versus observed behaviour, a command that catches the actual symptom, observed red evidence, repeated reproduction and shrinking one part at a time. Expanded V1's reproduce-first step into an explicit gate before hypotheses. Kept Pocock's redaction rule: mask secrets in recorded commands and output. Adopted Pocock's stop when a red loop cannot be built; report attempts and missing evidence rather than guess. Did not bundle the human-driven shell template or its tool catalogue: the core uses the project's commands and harness. |
| Hypotheses and tracing | 1, 2, 3, 4, 5 | Combined V1's narrow probes with backward tracing through callers and component boundaries. Followed the brief's one hypothesis and stated prediction at a time instead of Pocock's mandatory three-to-five ranked list. Kept recording results and removing failed probes. After two failed predictions, require identifying and directly testing their assumptions, adapting pstack's shared-premise rule rather than Superpowers' three failed fixes or mandatory architecture discussion. Stop with results and missing evidence when no testable hypothesis remains. |
| Root cause and regression | 1, 2, 3, 4, 5 | Kept a regression from the reduced case and an explanation of why the symptom appeared downstream. Adapted pstack's distinction between handling a legitimate state and hiding an invalid one. Left general testing, test seams and verification rules in build. Did not adopt Pocock's optional absence of a regression test, Superpowers' blanket guards at every layer, or pstack's search-and-fix of every instance outside the current task. |
| Flaky failures | 1, 3, 4 | Moved bounded repetition, measured failure rates, condition waits and polluter isolation into a conditional file. Adapted the polluter search to the project's own runner and task-owned fresh environments, including order-dependent sequences and concurrent failures. The upstream helper runs npm tests one by one and checks for a file; no script or language-specific code is bundled. |
| Performance | 1, 3 | Moved baseline measurement and profiling into a conditional file. Made the same before/after command explicit, with workload, environment, warm-up, sample count, units and spread held visible. Require an existing limit or known-good comparison, and ask for a target when neither exists, so a speedup alone is not called a fix. |
| Cleanup and report | 1, 2, 3 | Kept Pocock's tagging rule: mark every temporary probe with one tag unique to the task and search for that tag to check cleanup. Remove instrumentation before verification and limit scratch cleanup to the task's own artifacts after their last use on success. On stops or blocked reports, keep reproduction files and name them for the person to keep or delete. Require the original scenario to pass before calling the fix done; a remaining failure returns to step 2 with that case. Report cause, why the symptom surfaced where it did, evidence, fix and regression. Check the task's diff before committing, then follow build's commit, clean-tree and final-check steps. |

## Use

- No real project task yet. The author's temporary fixture trial and
  walkthroughs for this item are recorded in its PR description. They are
  not independent reviews, harness invocation trials or real project use.
- Record the first real kauri task and what this skill helped find here
  before rollout beyond kauri, as decision 9 requires.

## Notices

The following MIT terms apply to the adapted material credited above,
including V1's Matt Pocock adaptation.

```text
MIT License

Copyright (c) 2026 Mark Bell
Copyright (c) 2026 Matt Pocock
Copyright (c) 2025 Jesse Vincent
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
