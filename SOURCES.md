# Installer and README: sources

## Sources

| Source | Revision | Licence | What was used |
|---|---|---|---|
| fid: D1 and D2 in `docs/reset/2026-10-31-reset-decisions.md`; decisions 9 and 10 in `docs/reset/2026-12-13-jig-skills-review.md` | `226f8f495b818038d9528c1e3423fde2f4fb74e0` | MIT, Mark Bell | Plain copies, committed updates reviewed with git, copy-once loops, install tags and kit names. No implementation copied. |
| jig: `AGENTS.md`, `docs/plan/v0.1.0.md`, `docs/briefs/install.md`, `README.md`, `agents/reviewer/` and `skills/` | `1ae4909c5c81b4c24e8447b1be0a947b7bc4c509` | MIT, Mark Bell; individual sources retain their own notices | Scope, all eleven skill descriptions, the reviewer template and whole-folder layout. The install session's orchestrator addendum, 2026-12-14, settles rendered names, profile paths, V1 folder replacement, dirty-source refusal and offline Codex evidence. |
| [Claude Code subagents](https://code.claude.com/docs/en/sub-agents.md) | Fetched 2026-12-14 by the orchestrator | Documentation reference; no prose or code copied, no reuse licence asserted | Verified `.claude/agents/` Markdown with YAML frontmatter, required `name` and `description`, and the body as instructions. |
| [Codex manual: Custom agents](https://developers.openai.com/codex/codex-manual.md) | Fetched 2026-12-14 by the orchestrator; docs matched to installed codex-cli 0.177.4 | Documentation reference; no prose or code copied, no reuse licence asserted | Used the documented standalone `.codex/agents/*.toml` format with `name`, `description` and `developer_instructions`. Model and permission settings inherit from the launcher. CLI loading of the rendered custom agent remains unconfirmed. |

## Changes and reasons

`install.sh` is original POSIX-shell/Python-standard-library code. It checks
all managed paths before writing, replaces whole same-name folders, renders
the two reviewer formats, records the commit and tags, and leaves an
existing loop alone. Project checks include ignored content to protect
uncommitted work. Following the orchestrator's reconciled reviews, rounds 1
and 2 (2026-12-14 and 2026-12-15), source folders come from the recorded commit, listed
with `git ls-tree` and read with `git cat-file --batch`. This bypasses local
archive attributes and line-ending conversions. Files receive mode `0644`
or `0755` from Git's executable bit; symlinks remain links and other modes
refuse. Tracked and untracked, not-ignored source changes still refuse;
ignored caches and empty untracked folders are not copied. This replaces
the addendum's working-tree source rule under D2, open to Mark's veto.

Parent directory checks and replacing leaf symlinks before writing keep
writes within managed paths. Managed paths in other repositories and
project files with `assume-unchanged` or `skip-worktree` flags refuse before
writes. Index gitlinks at, above or below managed paths also refuse, even
without an initialised submodule. The project path must be the work tree
root. All copies, relative links and rendered files are staged on their
target filesystem before any target is published. Publication creates missing
parents and renames only managed leaves, keeping existing parents. Existing
files are compared as bytes. A preparation failure leaves the installed paths
unchanged and a first install retryable. A loop created during preparation is left alone.
Identical copies are skipped so repeating a committed install also
preserves timestamps. Git routing environment variables are cleared for
each git call; config-file selection is preserved so fixtures can isolate
global and system config. Optional index writes and replace objects are disabled.
The round-3 reconciled findings (2026-12-15) also select skill roots only from
committed trees, refuse linked reviewer sources, traversal errors and git status
warnings, and read index filenames as bytes. Python runs
in isolated mode so a project cannot shadow standard-library imports.
Refusals include the offending status lines or git's error message. Tags
are sorted by name. These checks make the script longer than D2's approximate
50-line sketch; it remains one small script, with no update machinery.

The reviewer Load step names `.agents/skills/` in an installed project and
`skills/` in a jig checkout. The same instructions serve both rendered
copies and direct reviews of jig. The README lists the full v0.1.0 pack,
the plain-copy install/update workflow and both review locations.
The kauri trial showed that a project's `build/` ignore rule can hide the
copied build skill. The README explains force-staging that path for review;
the installer does not edit project ignore rules.

`tests/install_test.py` uses real disposable git repositories and tests the
installer as a process. It needs only Python 3.11's standard library, git
and POSIX sh. Its fixtures ignore inherited git routing, global/system git
configuration, signing and hooks, and use Mark's name with an empty email.
Refusal tests also pin both repositories' index bytes against optional writes.
They copy only tracked source paths, so the loop self-test's ignored caches
do not enter the fixtures. Fixtures use canonical directory modes and Git's
executable bit for files, so exact snapshots work under different umasks.

## Use

The install item's PR records the self-test and a trial install into a
scratch clone of kauri. That is installation evidence; no real kauri task
has used this installer yet.
