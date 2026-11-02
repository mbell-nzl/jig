# review-code: sources

Every piece of the kit records where it came from, its licence, and what was
changed and why (fid decisions record, D14).

## Sources

| # | Source | Version | Licence |
|---|---|---|---|
| 1 | Addy Osmani, [agent-skills](https://github.com/addyosmani/agent-skills): `skills/code-review-and-quality/SKILL.md` and `agents/code-reviewer.md` | [`8bfcc1f`](https://github.com/addyosmani/agent-skills/tree/8bfcc1f9916f2eea55494d8c1fa7f4bde867dd9e), 31 October 2026 | MIT, Addy Osmani (notice below) |
| 2 | Google, [The Standard of Code Review](https://github.com/google/eng-practices/blob/3bb3ec25b3b0199f4940b1aa75f0ac5c5753301c/review/reviewer/standard.md), the origin of the code-health rule that source 1 paraphrases | [`3bb3ec2`](https://github.com/google/eng-practices/tree/3bb3ec25b3b0199f4940b1aa75f0ac5c5753301c) | CC BY 3.0 |

## What came from where

| Part of `SKILL.md` | From | Changed, and why |
|---|---|---|
| The standard | 1, Overview; 2 | Kept: approve once the change definitely improves the code's health, even if imperfect. Added that well-made work outside the task still doesn't pass, since the reset's scope rule keeps each PR to its task. |
| The five axes | 1, The Five-Axis Review | Kept, shortened. Web-specific checks (re-renders, XSS, pagination, async) became general ones: file paths, commands built from input, locks and transactions held across I/O. Correctness gained compatibility with existing data, and checking each part of the "done when". |
| Documentation and conventions | 1, Change Sizing and Dependency Discipline | Fixed size thresholds (100, 300 and 1000 lines) were dropped: size is a signal, and the project's own guides apply (fid `RESET.md`, "Refuse only on missing evidence"). The dependency-upgrade workflow was dropped; a new dependency is a stop-and-ask decision in fid's `AGENTS.md`, so it becomes **needs Mark**. |
| Propose the move | 1, Structural Remedies | Kept, shortened. |
| Severity guide | 1, Categorize Findings and the closing list of presumptive blockers | Mapped onto the reviewer's three labels. A change that makes the structure clearly worse is major, because it fails the standard. |
| Dropped | 1 | Review speed, change descriptions, the multi-model pattern, dead-code deletion by the reviewer (it only lists what's unused), handling disagreements, the checklist, and the pointers to other skills in that library. |

## Notices

### addyosmani/agent-skills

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

### google/eng-practices

The standard in `SKILL.md` paraphrases "The Standard of Code Review" from
Google's Engineering Practices documentation, © Google LLC, licensed under
[CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). It has been
shortened and reworded.
