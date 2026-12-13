---
name: setup-checks
description: Set a project's quality bar and local and CI checks at startup or after adding a surface. Use when named; not for running existing checks or writing a verify-app skill.
disable-model-invocation: true
---

# Set up checks

## 1. Detect

Read commands, CI, tests, surfaces, verify skills and `docs/quality-bar.md`.
Measure the current bar and runtime with existing commands. Finish with
an inventory of passes, blockers and gaps.

## 2. Agree the bar

Ask only what the repo cannot show, one question at a time, with a default
and its cost. Preserve settled choices on reruns.

| Question | Default if the person has no preference |
|---|---|
| Which dimensions matter? | Existing ones, tests, lint/types and security suited to the surfaces. |
| Which failures block? | Existing blockers and agreed additions once proven. |
| What numbers? | Hold today's measured baseline; zero lint/type errors. Explain each number. |
| Local runtime budget? | 90 seconds at handback; slower checks in a full local command also run in CI. |

Show the bar, tools and definition changes. Proceed when the person agrees,
including approval for edits to existing definitions. Unanswered choices
stay pending.

## 3. Record once

Write one row per dimension in `docs/quality-bar.md`: rule, number where
applicable, reason, command, blocking/reporting status and timing. Other docs
point here; check configuration implements it. Record performance budgets as
rows; do not add checks or tools for them.

Add to the project's `AGENTS.md`:

> Read `docs/quality-bar.md` before changing code. Changing a check's
> definition needs the person's approval, including commands, thresholds,
> scope, suppressions, skips and CI wiring. When the project gains a new
> surface, read `.agents/skills/setup-checks/SKILL.md` and rerun it.

Finish with every dimension enforced or marked pending with a reason.

## 4. Wire and guard

Use the project's make targets or task runner; add missing tools and
wrappers there. CI runs identical commands with matching prerequisites.
Make only proven `verify-<app>` journeys on isolated state needing no per-run
permission into noninteractive checks; retain evidence and cleanup. Leave
journeys needing permission before each run out, with their rows pending and
the reason. For a missing verify skill, read
[create-verify](../create-verify/SKILL.md).

Add checks for detectable new suppressions, skipped tests and lowered thresholds.
The test command must inspect test outcomes and fail on unapproved skips even
when the test runner exits zero. Guards and test checks read an exceptions list
in `docs/quality-bar.md`: rule, path or test ID, reason and person's approval.
Only approved entries permit the matching suppression or skip; changing that
list changes a check's definition and needs the person's approval.
Use the same agreed comparison base locally and in CI; fail if unavailable.
List review gaps, such as weakened assertions, below the quality-bar table in
`docs/quality-bar.md`. Ratchet updates need approval.

Finish with working commands or reported blockers; keep blocked work pending.

## 5. Prove and hand over

Run exact commands. For new or changed gates, prove clean controls pass,
violations (including an unapproved runtime skip) and tool errors fail, and
thresholds work on both sides. Undo each trial change exactly; confirm
`git status --short` and `git diff` match their state before the trial.
Report commands, last output lines, evidence and untried CI runs.

Give the person exact repository-specific commands for their steps, including
making GitHub Actions jobs required. First read current protection and rulesets:
`gh api repos/<owner>/<repo>/branches/<branch>/protection` and
`gh api repos/<owner>/<repo>/rulesets`. Preserve all other rules. For existing
branch-protection status checks, add job names with `POST` to
`repos/<owner>/<repo>/branches/<branch>/protection/required_status_checks/contexts`;
for rulesets, extend the applicable ruleset while retaining its other settings.
The person runs the writes. Finish with each row proven or pending and remaining
steps assigned.

## With fid

Confirm keys against fid's `docs/specs/04_TRD_CONFIG.md` for the installed
version. In `.fid.toml`, map commands to `[checks.<name>]`: argv `run`
(no shell), positive `timeout`, and `defined_by` listing files that change what
a check runs: task runner, runner scripts, tool configuration and quality bar.
Put test paths in `[review] test_adequacy`, preserving existing review paths;
agree the list with the person or report it pending. These paths require
test-adequacy review before hand-off and done without making every test edit
Assured through `defined_by`.
Set every lane's `checks`; put lane-raising paths in `[lanes.assured].paths`.
Standard has no `paths` key. Preserve unrelated policy.

`.fid.toml` and `.github/workflows/**` are always Assured; `defined_by`
also raises changes to Assured. Definition edits still need person approval.
Policy activates after merge and fetch of `origin/<default>`: give the
person the exact fetch command. Until then, prove commands directly and
report mapping activation pending.
