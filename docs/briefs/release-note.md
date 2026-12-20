# Brief: release-note (jig v0.1.2)

jig #25 (`review-models`) merged on 2026-12-20 at `8ab3dfa`. It lets the
Assured separate review run on its own actor, model, command and usage
format. kauri asked for it: Mark wants kauri's primary review on
`openai/gpt-6.3-astra` and its separate review on `openai/gpt-6.2-sol`.
This PR writes the v0.1.2 release note and points the install instructions
at the new tag. Mark tags v0.1.2 after merging it. Written by gpt-6.1-sol,
reviewed by GPT-6.3 Astra.

Read first:

- `docs/releases/v0.1.1.md`, the model for the note's shape and tone;
- `README.md`, the install section that names the tag;
- jig #25's merged changes: `git diff cab6ecf..8ab3dfa -- loops/`, its
  description (`gh pr view 25 --repo mbell-nzl/jig`) and `loops/README.md`'s
  settings table and recording text;
- `docs/briefs/review-models.md`.

## What to write

- **`docs/releases/v0.1.2.md`**, in the shape of v0.1.1's note:
  - **What changed.** The four `LOOP_SEPARATE_REVIEWER_*` settings and their
    fallback to the reviewer's; the startup checks (actor clashes, empty
    commands, `--json` after the executable); how separate reviews are
    claimed and resumed after a restart; the check on a reused hold's model
    while fid reports it; the loop setting each round's reviewer actor and
    model from its own settings and printing a line when it replaces them;
    `review.json` kept as the agent wrote it, with `review-input.json` sent
    to fid; duplicate JSON keys refused before recording; a review or judge
    claim that finds no work exiting cleanly as before.
  - **Compatibility.** With none of the new settings set, the loop claims
    and runs reviews as v0.1.1 did. Say plainly what now behaves
    differently even then: attribution is set by the loop, the prepared
    input file is new, and duplicate keys are refused before fid sees them.
  - **Upgrade or install.** As v0.1.1's: an Assured change in a project
    with fid; check out the tag and reinstall; update the project's own
    `loops/` copy with this tag's changes to `loops/loop.py`,
    `loops/selftest.py`, `loops/selftest_stubs.py`, `loops/README.md` and
    `loops/SOURCES.md`, keeping project-specific changes; run
    `sh loops/selftest.sh` and the project's checks before restarting. Then
    a short example of setting the separate reviewer, using kauri's choice
    of models.
  - **fid's loop.** fid's own copy takes the same change later, as a fid
    task using this release as the reference.
- **`README.md`:** change the install section's tag from `v0.1.1` to
  `v0.1.2`, and nothing else unless the README names the latest release
  elsewhere.

Change nothing under `loops/` or `skills/`.

## Done when

`docs/releases/v0.1.2.md` describes #25's changes accurately against the
merged code, says what changes for existing projects and how to upgrade,
and the README's install section names v0.1.2.
