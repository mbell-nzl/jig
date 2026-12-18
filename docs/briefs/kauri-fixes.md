# Brief: kauri-fixes (jig v0.1.1)

kauri's first Phase 0R task, on 2026-12-18, found two problems in the kit.
Mark asked for both to be fixed in jig and released as v0.1.1, so that every
project gets the same fix. fid's own copy of the loop gets the same change
afterwards, as a fid task that copies this one, so write it as the reference.
This is one PR, written by gpt-6.1-sol and reviewed by GPT-6.3 Astra.

Read first:

- `loops/loop.py` (`leftover_section`, `file_leftovers`),
  `loops/selftest_leftovers.py`, `loops/README.md` (step "File the report's
  `## Left over` items") and `loops/prompts/builder.md`;
- `skills/orchestrate/SKILL.md` (step 4 and "With fid") and
  `skills/plan-work/SKILL.md` (filing with fid);
- in fid (`/home/mark/projects/fid`): `docs/reset/2026-10-31-reset-decisions.md`,
  the "Work model" table and item 8 of "What `done` requires" (search for
  "Routine: plus a test-adequacy review").

## 1. The loop stops on prose in `## Left over`

**What happened.** The builder prompt asks the report to end with
`## Left over`, holding one bullet per discovered task, or `None.`. kauri's
fix-round builders twice wrote a line after `None.`, such as `Final git
status --short: exit 0, clean tree.`. `leftover_section` raises on any line
in the section that isn't a bullet or an indented continuation, so the loop
stopped before publishing and parked the task. The resumed session wrote the
same report, so restarting didn't help. kauri now patches the report in a
private wrapper.

**Mark's rule.** The loop must never stop on the wording of a report. Format
gates that blocked work were the worst part of fid's old V1 workflow. File
what the loop can recognise as a task, and keep everything else visible to
the reviewer and the person.

**What to build in `loops/loop.py`:**

- **Bullets are tasks, as today.** Each top-level bullet with text (`-`, `*`,
  `+` or a numbered item) in a real `## Left over` section is one task: its
  first line is the title, indented continuation lines are detail, and the
  same text twice is filed once. Fenced blocks still can't declare a
  section.
- **Everything else is kept, not refused.** Any other line in the section
  stays in the PR body unchanged, in its original order after the filed
  items: prose before, between or after bullets, an empty bullet, and
  `None.` followed by text. Drop a bare `None` or `None.` line only when
  the section files at least one task, since a listed task is never
  dropped.
- **Repeated sections.** Handle each real `## Left over` section in place,
  with the same rules. Don't stop.
- **One log line** when anything was kept rather than filed, for example
  `left over: kept 1 line of prose in the PR body (FID-…)`, so the
  orchestrator can see it in the loop's log.
- **Unchanged:** an absent section means no tasks; a section that files
  nothing leaves the report as the PR body exactly as written; the loop
  still stops on configuration errors (`LOOP_BACKLOG_EPIC` unset, or a
  builder actor that isn't an agent); retry keys stay as they are, so a
  resumed task never files a task twice.

**`loops/prompts/builder.md`:** say that `## Left over` is the report's last
section and that nothing follows it. Keep the rest of the paragraph.

**`loops/selftest_leftovers.py`:** keep the existing accepted cases. Replace
`test_invalid_report_stops_before_filing` with cases that check the loop
doesn't raise, files exactly the bullets, and keeps the other lines in the
PR body in order:

- kauri's case: `None.` then `Final git status --short: exit 0, clean tree.`
  (no task; the PR body is the report unchanged);
- prose only; an empty bullet; `None.` then a bullet (the bullet is filed,
  the `None.` line dropped); prose between two bullets; two `## Left over`
  sections.

Keep the configuration-error tests in `loops/selftest.py` unchanged.

**`loops/README.md`:** replace "Other prose or repeated sections stop the
loop before any filing" with the new behaviour.

## 2. Routine work and reviews

**What happened.** kauri's AGENTS.md says a fresh session on the other model
reviews every PR. It copied that line from fid's AGENTS.md, which predates
fid's lanes. fid's design differs (decisions record, work model): Routine
work needs its checks, plus a test-adequacy review only when test files
change; Standard adds a code review; Assured adds a separate review and a
person's approval. The judge runs in shadow in every lane. The loop
schedules exactly the reviews fid requires, so a Routine task goes from
build to the judge. kauri's orchestrator read its AGENTS.md literally and
began arranging a review for each Routine task by hand.

Mark's call: Routine means no code review. When a docs-only change alters
what the project does, the orchestrator raises its lane to Standard when it
files the task, so fid schedules the review itself. The kit's skills should
say so, so the next project's orchestrator doesn't make the same mistake.

**What to change:**

- **`skills/orchestrate/SKILL.md`, the loop bullet under "With fid":** fid
  schedules the reviews each lane requires: none for Routine work unless
  test files change (then a test-adequacy review), a code review for
  Standard, and a separate review as well for Assured. Don't arrange
  reviews around the loop that fid doesn't require. When a docs-only task
  changes what the project does, raise its lane when filing it instead
  (see plan-work). Make clear that step 4's reviews are for work done
  outside the loop.
- **`skills/plan-work/SKILL.md`, the lane paragraph under filing:** a
  docs-only task is Routine by path and gets no code review. Raise it to
  Standard when its content changes what the project does, such as specs,
  security or quality rules, or runbooks, so a reviewer checks it against
  the brief. Raising is allowed; only the person lowers a lane.
- **`skills/build/SKILL.md`:** where it asks for a `Left over` section,
  say it is the report's last section.

## 3. Release

- `docs/releases/v0.1.1.md`: what changed and why, in the style of
  `v0.1.0.md`, and how a project upgrades: reinstall from the tag, as an
  Assured change in a project with fid. kauri reinstalls and drops its
  wrapper workaround. A project not yet installed, such as hearth, installs
  v0.1.1.
- `README.md`: the install example names `v0.1.1`.
- Record each change in the changed files' `SOURCES.md` (`loops/`,
  `skills/orchestrate/`, `skills/plan-work/`, `skills/build/`), citing kauri's
  report of 2026-12-18 and Mark's decisions of the same day.

Don't tag: Mark tags after he merges.

## Checks

Run jig's checks as `AGENTS.md` says, including `sh loops/selftest.sh` and
the skill trigger tests if they cover the changed descriptions, and show each
command with its last output line in the PR.

## Done when

Sections 1–3 are built as written; no report wording, fence or unusual
character can stop the loop or lose a bullet or a line of the report; existing
reports file the same tasks with the same retry keys as v0.1.0; and jig's
checks (install tests, `sh loops/selftest.sh`, the orchestrate script tests)
pass, each shown in the PR with its last output line.

## Decided during review (2026-12-18)

The orchestrator settled this under Mark's delegation for minor technical
questions; Mark may reverse it.

- **Line breaks other than LF.** v0.1.0 split report lines with
  `str.splitlines()`, so it also broke lines at a bare CR, vertical tab, form
  feed, `\x1c`–`\x1e`, NEL, U+2028 and U+2029. v0.1.1 splits on LF only (a CR
  before the LF belongs to the ending), so such a character stays inside its
  item and fid's checks decide whether the item can be filed (round 2). This
  takes precedence over v0.1.0 compatibility: a report containing one of
  those characters may file different tasks or keys from v0.1.0. Every other
  report v0.1.0 filed must give exactly the same tasks, criteria and retry
  keys. The release note says so. Such characters don't appear in
  builder-written reports in practice, and the difference matters only to a
  filing interrupted by the upgrade itself.
