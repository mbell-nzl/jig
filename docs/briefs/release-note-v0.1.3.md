# Brief: release-note-v0.1.3 (jig v0.1.3)

v0.1.3 is jig #27, #28, #29 and #30. This PR writes its release note and
points the install instructions at the new tag. Mark tags v0.1.3 after
merging it. Written by gpt-6.2-sol, reviewed by a fresh gpt-6.2-sol session
(review level One; Mark has asked to keep GPT-6.3 Astra off jig PRs for now,
to save Codex usage). This branch starts from #30's branch; if #30 hasn't
merged yet, don't describe it as merged.

Read first:

- `docs/releases/v0.1.2.md`, for the note's sections;
- `README.md`, the install section that names the tag;
- the changes: `git diff v0.1.2..HEAD -- skills loops`, and the briefs
  `one-home.md`, `plan-sizing.md`, `orch-helper.md` and `loop-sessions.md`
  in `docs/briefs/`.

## What to write

**`docs/releases/v0.1.3.md`**, shorter than v0.1.2's note. Say what a person
or agent now does differently and leave the detail to the files it links to:

- **What changed**, one short entry for each:
  - #27: with a tracker, `plan-work` keeps criteria, order and status there;
    a brief holds only the reasoning the tracker can't.
  - #28: how `plan-work` decides what gets its own slice, and when
    `orchestrate` gets a cold read of a plan.
  - #29: the helper `skills/orchestrate/scripts/fid-orch.py` (`state`,
    `ready` and `watch`), handing over between orchestrator sessions, and
    naming the orchestrator on the answers it gives for a person. Say which
    files and settings it reads in a project and where it writes.
  - #30: sessions no longer receive `fid next`'s queue, and builders wait in
    long steps.
- **Compatibility.** What behaves differently in a project that upgrades and
  changes nothing else. Check each statement against the code.
- **Upgrade or install.** As in v0.1.2's note: an Assured change in a project
  with fid, check out the tag, reinstall, review the diff. The installer
  leaves an existing `loops/` alone, so say exactly which loop files to update
  by hand for #30, keeping the project's own changes, and to run
  `sh loops/selftest.sh` and the project's checks before restarting.
- **fid's loop.** fid already has both loop changes (fid #350 and #352); they
  came from there.
- **Not in this release.** `watch` reports at the first event; grouping events
  is planned. `catch-up`, `orchestrate` and `retro` still seal the judge's
  call on every change.

**`README.md`:** change the install section's tag from `v0.1.2` to `v0.1.3`,
and nothing else unless the README names the latest release elsewhere.

Change nothing under `loops/`, `skills/` or `tests/`. If a skill and the code
disagree, report it under "Left over" and don't fix it here.

Run jig's three full suites, one at a time (the loop self-test, the installer
tests and the orchestration script tests, with `tests/fid_orch_test.py`), and
give each command and its last line in the PR.

## Done when

`docs/releases/v0.1.3.md` describes #27 to #30 accurately against the code,
says what changes for existing projects and how to upgrade, and the README's
install section names v0.1.3.
