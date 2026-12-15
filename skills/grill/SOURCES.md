# grill: sources

## Sources

| # | Source | Commit | Licence |
|---|---|---|---|
| 1 | jig: `AGENTS.md`, `docs/plan/v0.1.0.md` and `docs/briefs/{grill,own-words,plan-work}.md` | `f01a16c3b6eb29c549ae25afbb37b8af5a2a8fd4` | MIT; see [LICENSE](../../LICENSE) |
| 2 | fid: `docs/reset/2026-12-13-jig-skills-review.md`, decision 3 and "Revisions after Mark's first read"; `cmd/fid/{answer,status}.go`, `cmd/fid/waiting_test.go`, `cmd/fid/testdata/waiting/status.txt` and the waiting/answers section in `docs/specs/06_DESIGN_PLAN_CLI.md` | `226f8f495b818038d9528c1e3423fde2f4fb74e0` | MIT; fid's `LICENSE` |
| 3 | Matt Pocock, `mattpocock/skills`: `skills/productivity/grilling/SKILL.md` and `skills/engineering/domain-modeling/{SKILL.md,ADR-FORMAT.md,GLOSSARY-FORMAT.md}` | `8497ce434abe59d36dc159ef47d46b4f84912c4f` | MIT, Matt Pocock; notice below |
| 4 | Mark's installed `grill-with-docs`: `SKILL.md`, `ADR-FORMAT.md` and `CONTEXT-FORMAT.md`, matching Matt Pocock's `skills/engineering/grill-with-docs/` | `e7df78bb81da39c537be810e622d2b90bbdc7dc5` (exact upstream match for all three files) | MIT, Matt Pocock; licence checked at this commit; notice below |
| 5 | Addy Osmani, `addyosmani/agent-skills`: `skills/interview-me/SKILL.md` | `57d90c8b288b6d87787e6451f24af6e095ef4488` | MIT, Addy Osmani; notice below |
| 6 | V1: `project-docs/skills/domain-language-grill/SKILL.md`, with `THIRD_PARTY_NOTICES.md` | `8fdd7d22c80ec508646ce53d0fae112f5b9216a2` | MIT; V1's `LICENSE` and Matt Pocock notice in `THIRD_PARTY_NOTICES.md` |
| 7 | jig: `skills/catch-up/design-call.md` and `docs/briefs/consistency.md` | `dab44bcacac37eb0083b43a16b041c1969c3c426` | MIT; see [LICENSE](../../LICENSE) |

Sources 1 to 6 read on 2026-12-13; source 7 on 2026-12-15.
`external/` is the documented checkout at
`/home/mark/projects/external`: `mattpocock-skills` and `osmani-agent-skills`.
fid is at `/home/mark/projects/fid`; V1 is at
`/home/mark/projects/agentic-coding-project-starter-kit`. The installed copy
is the user-level source named in the brief. It has no git metadata; a
byte-for-byte comparison against source 3's git history established source
4's commit. The source files in the versioned checkouts were clean.

## What was taken, changed and why

| Part | From | Taken and changed |
|---|---|---|
| Interview contract and invocation | 1, 2 | Carried the brief's nine decisions and the current named-only settings. Pointed the opening to `own-words` and the completed design to `plan-work`, keeping their work outside this skill. Kept the core independent of fid. |
| Decision tree and facts | 3 | Kept prerequisites, tree updates and the agent's responsibility to investigate facts. Replaced whole-frontier rounds with the single most foundational ready decision. Left out subagent dispatch, as the brief requires. |
| Decision messages | 1, 2, 5 | Combined inline mechanisms, options with costs and benefits, full output examples, a justified pick, progress and minor defaults for veto. Added a rough confidence and the unknown behind it from `interview-me`; confidence never substitutes for the person's choice or final confirmation. A detail request keeps the same decision open. |
| Shared design-call format (2026-12-15) | 7 | Replaced the repeated mechanism, options, pick and question format with a pointer to `catch-up`'s `design-call.md`, as the consistency brief decides. Kept the interview's progress label, confidence, minor items, waiting and detail-request rules here. |
| Actual intent and completion | 5 | Kept probing conventional answers for the desired outcome, a concrete final restatement and explicit confirmation. Dropped the numeric stop threshold, predictions about future answers, other lifecycle skills and the optional-save gate: this brief requires every decision saved as it lands and all choices settled before the handoff. |
| Inline records and language | 3, 4, 6 | Kept immediate glossary and architecture updates, canonical terms, concrete scenarios and code cross-checks. Kept existing ADR and glossary locations; propose the running decisions file for the person's veto before the first write, so an existing log does not silently override their choice. Replaced fixed V1 paths and `DEC-NNN` assumptions with project conventions and portable defaults. All choices go in the running file; architecture changes also update ADRs, rather than limiting records to hard-to-reverse choices. |
| Record formats | 3, 4 | Adapted the short ADR and glossary formats into `recording.md`, loaded only before writing. Kept superseded records with links instead of upstream's ADR deletion so readers can see the history without git. Added the running decision tree, rationale, alternatives and links so an interrupted interview can resume. |
| Parked questions | 1, 2 | Look up tasks waiting for the person with `fid status` before mapping decisions. Per the orchestrator's round 2 reconciliation with jig #10, give the person the `fid answer` line from `catch-up`'s **With fid** section, with the chosen option written out in full. `catch-up` owns the command; the person records the answer. Filing the design remains with `plan-work`. |

## Use

- 2026-12-13: author illustration for an invented CSV export decision in
  this item's PR description. It demonstrates the message format, not a
  live interview or independent review.
- No real project task yet. Record the first kauri design interview, its
  task and decision-file references, and what it showed before rollout
  beyond kauri, as the skills review's decision 9 requires.

## Notices

### Matt Pocock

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

### Addy Osmani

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
