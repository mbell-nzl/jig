# Brief: `install.sh`, the plain-copy install, and the README (slice 5)

Written by gpt-6.1-sol in a fresh session; reviewed by GPT-6.3 Astra and a
fresh Claude Opus 5.5 session with `review-code` and
`review-test-adequacy`. Follow `AGENTS.md`, including "Code in jig".

## Job

A short script that installs the kit into a project by copying, as D2
decided, and an updated README that says what the kit holds and how to
install it.

## Read first

- fid's `docs/reset/2026-10-31-reset-decisions.md`, in
  `/home/mark/projects/fid`: D1 (no upgrade or rollback machinery) and D2
  ("Install is a plain copy").
- fid's `docs/reset/2026-12-13-jig-skills-review.md`: decision 9 (tags at
  each install) and decision 10 (names).
- This repo's `README.md`, `agents/reviewer/AGENT.md` and `skills/`.
- Current documentation for Claude Code subagents (`.claude/agents/*.md`)
  and Codex custom agents (`.codex/agents/*.toml`) for codex-cli 0.177.1.
  Check the formats; don't assume them.

## Decided (D2)

1. `install.sh <project>` copies each folder under `skills/` whole into
   `<project>/.agents/skills/`, replacing a folder of the same name, and
   creates a relative symlink for it in `<project>/.claude/skills/`.
2. It renders `agents/reviewer/AGENT.md` into the Claude Code and Codex
   agent formats in `<project>/.claude/agents/` and
   `<project>/.codex/agents/`.
3. It copies `loops/` into `<project>/loops/` only if that folder doesn't
   exist yet: after that the project owns its loop.
4. It writes the jig commit it copied from (and the tag, when the commit
   has one) to `<project>/.kit-version`.
5. It touches nothing else. Folders it doesn't manage (for example V1's
   skills) stay; the project's setup removes those.
6. It refuses, changing nothing, when the project isn't a git work tree or
   any managed path has uncommitted changes, because the committed copy is
   how the person reviews an update (`git diff`).
7. Running it twice in a row changes nothing the second time.
8. POSIX shell or Python's standard library, about 50 lines; no
   dependency.

## Tests

A self-test (`tests/install_test.sh` or similar, standard tools only) that
runs against temporary git repositories: a fresh install's layout, the
links, the rendered agents, `.kit-version`, an idempotent second run, the
refusal on uncommitted changes in a managed path, an existing `loops/`
left alone, and an unmanaged skill folder left alone.

## README

List the eleven skills, the reviewer and its three profiles, and the loop,
each with one line on what it's for; how to install; and how to update
(run the script from a newer tag, read the `git diff`, commit).

## Leave out

Uninstall, upgrade or rollback commands; three-way merges; anything that
edits a project's own files outside the managed paths.

## Done when

The script, its self-test and the README exist, the self-test passes, and
the PR shows an install into a scratch clone of
`/home/mark/projects/kauri` (made with `git clone`, never the real
checkout) with its `git status` afterwards.
