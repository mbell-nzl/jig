# build: sources

## Sources

| # | Source | Commit | Licence |
|---|---|---|---|
| 1 | jig: `AGENTS.md`, `docs/plan/v0.1.0.md`, `docs/briefs/build.md`, `skills/review-test-adequacy/SKILL.md` and its `SOURCES.md` | `f01a16c3b6eb29c549ae25afbb37b8af5a2a8fd4` | MIT, Mark Bell; the existing test profile also carries Addy Osmani's MIT notice, retained below |
| 2 | fid: `docs/reset/2026-12-13-jig-skills-review.md` (decision 2 and its evidence), `loops/prompts/builder.md` and `AGENTS.md` ("How we work", "Evidence" and "Stop and ask Mark when") | `226f8f495b818038d9528c1e3423fde2f4fb74e0` | MIT, Mark Bell |
| 3 | Matt Pocock, `mattpocock-skills/skills/engineering/tdd/`: `SKILL.md`, `tests.md` and `mocking.md` | `8497ce434abe59d36dc159ef47d46b4f84912c4f` | MIT, Matt Pocock |
| 4 | Lauren Tan, `cursor-plugins/pstack/skills/`: `tdd/SKILL.md`, `principle-test-behavior-not-implementation/SKILL.md` and `principle-prove-it-works/SKILL.md` | `c6a1d764ee9eb0308ee099e17c04e566c76128b9` | MIT, Lauren Tan; checked `pstack/LICENSE` |
| 5 | Jesse Vincent, `superpowers/skills/verification-before-completion/SKILL.md` and `superpowers/skills/test-driven-development/writing-good-tests.md` | `522986dabe61efd8bee711a6ffe30df679cf6195` | MIT, Jesse Vincent |

The external repositories are under the documented checkout location
`/home/mark/projects/external`; fid is at `/home/mark/projects/fid`. These
source checkouts were clean at the commits above when read on 2026-12-13.

## What was taken, changed and why

| Part | From | Taken and changed |
|---|---|---|
| Scope and stopping for decisions | 1, 2 | Generalised fid's one-task builder habits to any project. The project's brief and criteria govern; unanswered product or design decisions go to the person early, and unrelated discoveries go to "Left over". Kept fid's commands in one removable section. |
| Testing as one shared home | 1, 2 | Decision 2 replaces a separate `tdd` skill with test quality inside `build`. Moved coverage, observable assertions, boundary doubles, determinism, isolation, names and changed-expectation rules from the test profile here. The profile keeps claim mapping, review probes, finding evidence and severity. The evidence was 16 major test-adequacy findings across 89 tasks, mostly missing protection for promised behaviour rather than red/green order. |
| One failing test at a time and anti-patterns | 1, 3, 4, 5 | Adapted the cheap public-boundary loop, observable outcomes, independently derived expectations, boundary mocking, mock drift and the warning against writing all tests before implementation. Retained the test profile's constant and mock tautologies and pstack's warning about assertions on data the test built itself. Followed the brief instead of requiring user approval for each test boundary, skipping all tests when a seam is expensive, or reserving refactoring for review. Wiring and configuration skip red/green, while promised behaviour still needs a test. |
| Claims at their own level | 1, 4, 5 | Kept the profile's distinction between a system claim and a unit test, and between wiring and the behaviour it enables. Assert the real outcome rather than a proxy or a source-text match. Kept specific errors where they are the contract rather than adopting a blanket ban on checking error text. |
| Bounded mutation sweep | 1, 2, 5 | Turned the brief's high-risk requirement into a conditional reference: one wrong edit per behaviour-bearing change, in an untracked temporary copy including current task changes and new tests, with a test for every survivor and results in the PR description. Mapped fid's Assured lane to high-risk. Moved the existing review profile's probe outcome criteria here, with a pointer from the profile so classification has one home. The builder's sweep differs from the reviewer's independent one-to-three probes and never edits tracked files. |
| Checks, evidence and report | 1, 2, 4, 5 | Retained targeted runs during work, full checks after the last commit, finished commands with observed output, honest failures, and the PR report fields. Followed the brief's session evidence and post-commit order instead of Superpowers' per-message full-command gate and pre-commit order. Left loop variables, ledger restrictions, retry keys, response JSON and backlog ingestion with the loop prompt. |

The existing test profile's `SOURCES.md` records its earlier derivations.
Its shared rules retain that provenance here, including Addy Osmani's
notice. No source code or language-specific commands were copied.

## Use

- No real project task yet. The author's walkthroughs for this item are
  reported in its PR description; they are not independent reviews,
  harness invocation trials or real project use.
- Record the first real kauri tasks and what this skill helped catch here
  before rollout beyond kauri, as decision 9 requires.

## Notices

The following MIT terms apply to the adapted material credited above.

```text
MIT License

Copyright (c) 2026 Mark Bell
Copyright (c) 2026 Matt Pocock
Copyright (c) 2026 Lauren Tan
Copyright (c) 2025 Jesse Vincent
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
