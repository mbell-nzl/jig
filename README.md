# jig

Mark's agent kit: eleven skills, a cross-model reviewer with three profiles,
and a default loop. The skills work with or without fid; the loop uses fid.
A jig holds the work and guides the tool, so the same cut comes out right
every time.

## What it holds

| Item | What it's for |
|---|---|
| `grill` | Interview about the design, one decision per message, and record the answers. |
| `own-words` | Restate the goal; add `last` to re-pitch the agent's last message plainly. |
| `plan-work` | Write an epic brief, slice tasks and define how to verify the goal. |
| `create-verify` | Write a project's `verify-<app>` skill to launch and drive the real app. |
| `maintain-verify` | Check every mapped feature and keep an existing verify skill honest. |
| `setup-checks` | Agree the quality bar and wire its local and CI checks. |
| `build` | Implement one task, test its promised behaviour and verify before reporting. |
| `diagnose` | Reproduce a failure, find its root cause and prove the fix. |
| `catch-up` | Report what happened, what waits on Mark and the commands for each call. |
| `orchestrate` | Run a project through fresh builder sessions under Mark's delegation. |
| `retro` | Find friction across skills, checks, the loop and fid, and route fixes to their owners. |
| [Reviewer](agents/reviewer/AGENT.md) | Review one PR in a fresh session on the other model. |
| [Profile `code`](skills/review-code/SKILL.md) | Check correctness, simplicity, architecture, security and performance. |
| [Profile `test-adequacy`](skills/review-test-adequacy/SKILL.md) | Check whether tests would fail if the promised behaviour broke. |
| [Profile `skill`](skills/review-skill/SKILL.md) | Review a jig skill against its brief and kit conventions. |
| [Default loop](loops/README.md) | Drive fid's build, review and judge work; the project owns its installed copy. |

The v0.1.0 pack includes `orchestrate` and `retro`; they are being written
alongside the installer and land before the release. Each skill and the
reviewer have a `SOURCES.md` recording sources, licences and changes.

## Install

Use git, a POSIX shell and Python 3.9 or later. Check out the jig tag you
want, then run the script from anywhere, naming the project work tree root:

```sh
git -C /home/mark/projects/jig switch --detach v0.1.0
/home/mark/projects/jig/install.sh /path/to/project
git -C /path/to/project status --short
git -C /path/to/project diff
```

The script copies every whole `skills/` folder from jig's recorded commit
into `.agents/skills/` and links it from `.claude/skills/` as
`../../.agents/skills/<name>`. Same-name folders are replaced, including
real folders in `.claude/skills/`. It
renders `.claude/agents/reviewer.md` and `.codex/agents/reviewer.toml`, and
writes the jig commit and any tags on it to `.kit-version`, one per line,
with tags sorted by name. Ignored files and empty untracked folders in jig
are not part of that commit and are not copied. Files come directly from
Git blobs, without checkout or archive conversions, with modes `0644` or
`0755` from Git's executable bit; committed symlinks remain links.
It copies `loops/` only when that path is absent. Other skills, agents and
project files stay as they are.

Review the installed copy and commit it. New files are untracked, so use
`git add -N <path>` to include a new path in `git diff`, or stage it and
read `git diff --cached` before committing. Commit the installed copies,
relative links, reviewer files, `.kit-version` and, on first install, the
loop.

Project ignore rules can hide a copied folder: kauri's `build/` rule hides
`.agents/skills/build/`. Use `git add -f <path>` for an ignored kit path,
then review `git diff --cached`. The installer leaves ignore rules alone.

The project path must be the root of a git work tree. The installer refuses
before writing if any managed path has staged, unstaged, untracked or ignored
changes, or if jig's `skills/`, `agents/` or `loops/` has tracked or untracked,
not-ignored changes. It reports the offending git status lines. Commit or
remove those changes before retrying. It also refuses managed project files
marked `assume-unchanged` or `skip-worktree`; clear those flags before
retrying. Managed paths must stay in the project's repository, with real
parent directories. A gitlink at, above or below a managed path also refuses,
even when its submodule is not initialised. An existing `loops/` is project
owned and does not block installation when dirty. All copies and rendered
files finish in staging before publication by renames. A preparation failure
leaves installed paths unchanged; retry after resolving the failure. A `loops/`
created during preparation stays project owned.
If publication fails, `git status` shows what was written; undo those paths
with `git checkout -- <paths>` for tracked files and `git clean -fdx -- <paths>`
for new files, then rerun.

Only `plan-work`, `build` and `diagnose` may trigger on their own. Run the
other skills by name: `/grill` in Claude Code or `$grill` in Codex, for
example. Reviewer profiles are loaded by the reviewer.

## Update

Check out a newer jig tag and run the same `install.sh <project>` command.
Read the project's `git diff`, then commit the copied changes. Each install
is tagged in jig; `.kit-version` records exactly which copy the project
received. Local edits inside managed skill folders are replaced once
committed; put fixes in jig before updating. The project's existing loop
stays as it is.

A repeat install after committing the managed paths changes no files. A
repeat before that commit refuses and leaves the uncommitted copy intact.

Run `python3 tests/install_test.py` to test the installer in temporary git
repositories (Python 3.11 or later, for the standard library TOML parser).
Run `sh loops/selftest.sh` for the loop's own tests.

## Reviewer

One fresh session, on the model that didn't write the change, reviews one
pull request. It runs every profile it's given in that session and returns a
verdict with ranked findings. Each profile is a skill, `review-<profile>`.

| File | What it is |
|---|---|
| [`agents/reviewer/AGENT.md`](agents/reviewer/AGENT.md) | The reviewer: inputs, procedure, severities, verdict, output |
| [`skills/review-code/SKILL.md`](skills/review-code/SKILL.md) | Profile `code`: five axes and the code-health standard |
| [`skills/review-test-adequacy/SKILL.md`](skills/review-test-adequacy/SKILL.md) | Profile `test-adequacy`: would the tests fail if the change were wrong? |
| [`skills/review-skill/SKILL.md`](skills/review-skill/SKILL.md) | Profile `skill`: skills against their briefs and jig's conventions |

### Running a review

Run from the project checkout with the PR's branch checked out and
everything committed. Read the installed reviewer for the harness being
used. The PR title and description go in on stdin, because a sandboxed
reviewer may not reach GitHub.

The prompt, filled in for the PR:

```text
You are the jig reviewer. Read .codex/agents/reviewer.toml (Codex) or .claude/agents/reviewer.md (Claude Code) and follow its instructions.
Review PR #<n> in this repository: branch <branch>, base main.
Task <id>: "<task>". Done when: "<done when>". Lane: <lane>. Written by <Claude or Codex>.
You are running on <model>, effort <effort>.
Profiles: code, test-adequacy. Round <n>.
The PR title and description are on stdin.
```

For a later round, add the previous review and the author's response to each
finding to the prompt.

When reviewing jig itself, change the prompt's first line to read
`agents/reviewer/AGENT.md` in the jig checkout. Its profiles live in
`skills/`; installed reviewers read `.agents/skills/` instead. Use the
`skill` profile for skill PRs and `code, test-adequacy` for code PRs.

Codex reviewing Claude's work:

```sh
gh pr view <n> --json title,body --jq '"# \(.title)\n\n\(.body)"' |
  codex exec -s workspace-write --ephemeral \
    -m gpt-6.1-sol -c model_reasoning_effort=xhigh \
    -o "$out/review.md" "$prompt"
```

Claude reviewing Codex's work:

```sh
gh pr view <n> --json title,body --jq '"# \(.title)\n\n\(.body)"' |
  claude --permission-mode auto \
    --model opus --effort xhigh -p "$prompt" > "$out/review.md"
```

`out` is a directory outside the checkout, such as `out=$(mktemp -d)`. A
`review.md` in the checkout would be an untracked file in the tree the
reviewer must leave clean, and easy to commit by mistake.

`workspace-write` and `--permission-mode auto` let the reviewer run tests and
probes; a read-only sandbox can't run Go tests, so its review would rest on
reading alone. State the model and effort in the command, so the posted
command records what produced the review.

### Posting the review

The session that launched the reviewer reads `$out/review.md` and posts one
PR comment:

```markdown
## Review: <Codex or Claude>, round <n>: <APPROVE or CHANGES>

Reviewer: a fresh <model> session (`<the command>`), launched by <model>.

### Output

<the review, quoted unchanged>

### Response

<each finding: fixed in <commit>, or answered with a reason>

### Exact prompt

<the prompt, in a text block>
```

## Licence

MIT; see [LICENSE](LICENSE). Parts of the reviewer are adapted from other
projects under their own licences; each folder's `SOURCES.md` says which.
