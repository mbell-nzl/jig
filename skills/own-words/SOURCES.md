# own-words: sources

## Sources

| # | Source | Commit | Licence |
|---|---|---|---|
| 1 | jig: `AGENTS.md`, `docs/plan/v0.1.0.md` and `docs/briefs/own-words.md` | `f01a16c3b6eb29c549ae25afbb37b8af5a2a8fd4` | MIT, Mark Bell; see [LICENSE](../../LICENSE) |
| 2 | fid: `docs/reset/2026-12-13-jig-skills-review.md`, decision 1 and the map's "Align: did that land?" row | `226f8f495b818038d9528c1e3423fde2f4fb74e0` | MIT, Mark Bell |
| 3 | Lauren Tan, pstack: `external/cursor-plugins/pstack/skills/in-your-own-words/SKILL.md` and `external/cursor-plugins/pstack/skills/bro/SKILL.md` | `c6a1d764ee9eb0308ee099e17c04e566c76128b9` | MIT; checked `pstack/LICENSE`, notice below |
| 4 | Matt Pocock: `external/mattpocock-skills/skills/productivity/wait-what/SKILL.md` | `8497ce434abe59d36dc159ef47d46b4f84912c4f` | MIT; checked the repository's `LICENSE`, notice below |

`external/` means the documented checkout at `/home/mark/projects/external`;
fid is at `/home/mark/projects/fid`. The listed files and their licences were
clean at these commits when read on 2026-12-13.

## What was taken, changed and why

| Part | From | Taken and changed |
|---|---|---|
| Scope and invocation | 1, 2 | Kept one tiny skill with two named uses. Added both harnesses' invocation settings from the current conventions. The skill works without fid and omits a "With fid" section, as the brief requires. |
| The person's goal | 3, `in-your-own-words` | Kept the goal and problem restatement. Added questions about uncertainty and what the agent got wrong, then a wait for the reply, so the person can correct the reading. |
| The last message | 3, `bro` | Kept a shorter, plain re-pitch of the agent's last message. Folded it into `own-words last` rather than adding a skill. Added the brief's requirement to preserve every fact and decision; the comparison also keeps questions, limits and uncertainty intact. |
| Context and glossary | 4 | Kept a little context first and the project's glossary terms, including the map for multiple glossaries. Replaced the named technical-English standard with plain words and explanations of unfamiliar terms, to meet the brief without requiring a writing standard. |
| Shared wording rules | 1 | Kept the restatement rules here for `grill` and `plan-work` to read through `../own-words/SKILL.md`; those skills are separate items. |

## Use

- 2026-12-13: the author walked through one invented goal exchange and one
  invented re-pitch exchange. Both appear in this item's PR description.
  These are illustrations checked by the author, not independent harness
  trials or real project use.
- No real project task yet. Record the first kauri task here before rollout
  beyond kauri, as decision 9 requires.

## Notices

From pstack's `LICENSE`:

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

From Matt Pocock's `LICENSE`:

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
