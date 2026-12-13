# review-skill: sources

## Sources

| # | Source | Commit | Licence |
|---|---|---|---|
| 1 | jig: `AGENTS.md`, `docs/plan/v0.1.0.md`, `docs/briefs/review-skill.md`, `docs/briefs/create-verify.md`, `docs/briefs/build.md` and `docs/briefs/install.md` | `fb3358980f27f2f648612e4baa272f901d07444c` (conventions, plan and review-skill brief); `0b184dd9204bc09e599fdd9b864f28495bf9a6c5` (create-verify, build and install briefs) | MIT, Mark Bell; see [LICENSE](../../LICENSE) |
| 2 | jig: `agents/reviewer/AGENT.md`, `skills/review-code/SKILL.md` and `skills/review-test-adequacy/SKILL.md` | `fb3358980f27f2f648612e4baa272f901d07444c` | MIT; the code profile's code-health standard credits CC BY 3.0 separately in its `SOURCES.md` |
| 3 | Matt Pocock: `external/mattpocock-skills/skills/productivity/writing-for-agents/SKILL.md` and `SKILL-MECHANICS.md` | `8497ce434abe59d36dc159ef47d46b4f84912c4f` | MIT, Matt Pocock; notice below |
| 4 | Anthropic: `external/anthropic-skills/skills/skill-creator/SKILL.md` | `c82f95bc9d46711013adb11f692bcd915f559ce0` | Apache-2.0, Anthropic, PBC; checked the skill's own `LICENSE.txt` |
| 5 | fid: `docs/reset/2026-12-13-jig-skills-review.md`, "Decisions taken" | `226f8f495b818038d9528c1e3423fde2f4fb74e0` | MIT, Mark Bell |

`external/` means the documented checkout at `/home/mark/projects/external`;
fid is at `/home/mark/projects/fid`. These sources were clean at the commits
above when read on 2026-12-13.

## What was taken, changed and why

| Part | From | Taken and changed |
|---|---|---|
| The nine checks | 1 | Turned the brief's requirements and kit conventions into review questions with a passage to quote and a concrete fix. Added real-task provenance from convention 10. Check 2 hands tools a brief chooses to check 1, and check 6 limits owners to files the skill can read where it runs. Syntax and other mechanical checks stay outside the profile. |
| Profile shape and severity guide | 2 | Used a short description, numbered review areas and a guide mapping skill findings to the reviewer's existing labels. The reviewer still owns procedure, severity, verdict and output. No code-health standard, testing rules or upstream wording from those profiles was copied. |
| Steps, pointers, sentence pruning and rule ownership | 3 | Adapted completion criteria, information hierarchy, context pointers, no-ops, negation and single-source guidance into checks. Used plain words rather than the source's theory. Shared prerequisites stay visible; only conditional detail moves out. Kept jig's named-profile loading rather than the source's human-only interpretation of disabled invocation. |
| Description check | 4 | Consulted for the description's role in selecting a skill. No text or code copied. Used jig's explicit invocation convention rather than the source's advice to encourage automatic triggering. |
| fid boundary, shared rules and rollout | 5 | Used decisions 1, 2, 7, 9 and 10: a complete core without fid, one home for testing rules, skill fixes in jig, real-task records after release, and names and descriptions that route correctly. The profile adds no fid procedure. |

The adapted writing guidance retains its MIT notice below. Anthropic was
consulted for an idea, without copying its expression or implementation.

## Use

- 2026-12-13: the author tried the profile on
  `skills/review-test-adequacy/SKILL.md` at jig commit
  `fb3358980f27f2f648612e4baa272f901d07444c`, treating it as a new skill.
  Findings and limits are in this item's PR description. This was an author
  trial, not an independent review or a real project task.
- No real project task yet. Record the first review in jig of a kit skill
  change arising from kauri's work, as decision 9 requires before rollout
  beyond kauri.

## Notice

```text
MIT License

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
