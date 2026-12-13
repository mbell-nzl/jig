# review-test-adequacy: sources

Every piece of the kit records where it came from, its licence, and what was
changed and why (fid decisions record, D14). Mark owns this profile.

## Sources

| # | Source | Version | Licence |
|---|---|---|---|
| 1 | V1 QA Reviewer prompt: `fid/project-docs/agents/qa-reviewer.md` in `mbell-nzl/v1-workflow-archive` | fid tag `v1-workflow-final` | MIT, Mark Bell (fid) |
| 2 | Addy Osmani, [agent-skills](https://github.com/addyosmani/agent-skills): `skills/code-review-and-quality/SKILL.md` and `agents/test-engineer.md` | [`8bfcc1f`](https://github.com/addyosmani/agent-skills/tree/8bfcc1f9916f2eea55494d8c1fa7f4bde867dd9e), 31 October 2026 | MIT, Addy Osmani (notice below) |
| 3 | fid's `AGENTS.md`, `RESET.md`, ADR-0013 and decisions record (D14) | fid `main`, 1 November 2026 | MIT, Mark Bell (fid) |
| 4 | jig's `AGENTS.md`, `docs/briefs/build.md` and `docs/plan/v0.1.0.md` | `f01a16c3b6eb29c549ae25afbb37b8af5a2a8fd4` | MIT, Mark Bell |
| 5 | fid's `docs/reset/2026-12-13-jig-skills-review.md`, decision 2 and its evidence | `226f8f495b818038d9528c1e3423fde2f4fb74e0` | MIT, Mark Bell |

Mark approved reading source 1 and nothing else from the V1 archive.

## What came from where

| Part of `SKILL.md` | From | Changed, and why |
|---|---|---|
| The question | 2, Review Process, step 2 ("Would the tests catch a regression if the code changed?") | Made the profile's single question. ADR-0013 records that most V1 review findings were weak tests rather than product bugs. |
| §1 A test for every claim | 2, `agents/test-engineer.md` (test at the right level); 3, D14 | Turned into a review check: every claim gets a named test, at the level of the claim. The wiring and configuration limit comes from D14's tdd slot (Pocock's limit: no TDD for wiring or configuration), which Mark confirmed for review on 2 November 2026. |
| §2 Both sides of every condition | 1, Hard Rules ("require both the qualifying and non-qualifying states") | Widened from V1's validation evidence to every condition, refusal, flag and guard the change adds. The surrounding cases come from source 2's test-engineer scenario table, judged by risk rather than required for every function. |
| §3 Probes | 2, Review Process, step 2 ("invert one condition, run the suite, restore"); 2, `agents/test-engineer.md` (Prove-It pattern) | Required whenever tests can run, one to three per review on the riskiest places, with a check that each file is restored and a duty to report every probe. The tests must pass before probing, and a probe counts as caught only when an assertion fails; a build or setup failure is inconclusive (from Codex's review of jig PR #1). The bug-fix probe (undo the fix; the new test must fail) replaces asking for evidence of TDD's red step, which a reviewer can't verify (Mark, 2 November 2026). It checks what fid's validation V10 measures: whether review catches a defect. |
| §4 Assertions | 2, `agents/test-engineer.md` (test behaviour, mock at system boundaries, avoid unreviewed snapshots); 3, `AGENTS.md` ("Test observable behaviour, not internals") | Merged and made specific. |
| §5 No weakened tests | 3, `AGENTS.md` ("Never delete or weaken a test to get green") | New in review form. |
| §6 Tests that can be trusted | 2, `agents/test-engineer.md` (independent tests, names that read as specifications, "a test that never fails is as useless as a test that always fails") | Added determinism and machine-state checks. |
| Severity guide | 1, 2 | Mapped onto the reviewer's three labels. Missing evidence for a claimed behaviour is major; incomplete coverage of lower-risk cases is minor. |
| Shared testing rules (2026-12-13) | 4, 5 | Moved the general testing rules into `../build/SKILL.md#testing` and made this profile apply its test-quality rules and anti-patterns. Red/green order and the sweep remain the builder's process; the profile's probes stand in for them in review. Moved probe outcome classification to `../build/mutation-sweep.md` and pointed there. Kept the review-specific claim-to-test map, coverage findings, independent one-to-three probes (including undoing a bug fix), weakening assessment and severity. The original derivations in the rows above still apply; build retains the inherited MIT notice too. |

## Use

- No new real project use recorded for this ownership change. The author's
  walkthroughs are in the build item's PR description; fresh independent
  reviews and kauri use remain separate from those walkthroughs.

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
