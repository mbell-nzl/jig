# Sessions

Read this before writing a session's prompt. Fill in every `<…>`, and give
paths in a prompt as absolute paths.
For tracked tasks, include the task's tracker record in the prompt. If
there is no brief, omit all references to it from the prompt and
accompanying text, including its path, read-first list and contents.

## Where things go

- Each session has a folder, `.orchestration/sessions/<task>/<step>/`, with
  `<step>` one of `build`, `build-2`, `build-3`, … for continuations,
  `fix-r<n>` or `review-r<n>-<reviewer>`. Write the
  prompt, and anything the session reads after it, to `stdin.md` there.
  `session.sh` adds `stdout.txt`, `stderr.txt` and `status`.
- The builder works in `.orchestration/worktrees/<task>`, on the task's
  branch, cut from the default branch. Each reviewer works in
  `.orchestration/worktrees/<task>-<reviewer>`, made with
  `git worktree add --detach <path> <head>`.
- Run the command the orchestration doc gives for the role, in its
  worktree: `sh <scripts>/session.sh <folder> <result> '<pattern>' <command>`.

## Builder

Result `pr.md`, pattern `^# `.

```text
You are building <task>, "<title>", in a fresh session. You are <model>,
effort <effort>. You are in a worktree on branch <branch>, cut from
<default branch>. Today is <YYYY-MM-DD>.

Read AGENTS.md and follow it, then the brief, <brief path>, and its "Read
first" list. Work as the build skill says (<path to build's SKILL.md>).
Change nothing outside this worktree except the files named below. Don't
push or open the PR: the orchestrator does both.

When you're done:
1. Commit your work as the project's commit convention says, and leave
   the tree clean.
2. Write the PR's title and description to <folder>/pr.md. Its first line
   is `# <title>`; the rest is the description the build skill asks for.

If the task or any brief is unclear, or the work would change a recorded
decision, don't guess. Commit what you have, write the question to
<folder>/question.md, say so in pr.md, and stop.
```

A builder started after a question was answered gets a new numbered folder
(`build-2/`, then `build-3/`, …); the earlier folder stays `ok`. Give it the
same prompt, plus the question, the answer and who gave it, and a line
saying the branch holds the earlier session's commits. Point its output
paths at the new folder. Retry a failed continuation in its own folder.

## Fix

Result `response.md`, pattern `^# Response`. After the prompt, `stdin.md`
holds the reconciled list, then the PR's title and description.

```text
You are fixing <task>, PR #<n>, in a fresh session: fix round <r>. You are
<model>, effort <effort>. You are in the task's worktree, on its branch.

Read AGENTS.md, the brief (<brief path>), the PR description and the diff
(`git diff <default branch>...HEAD`). The reviewers named in the
orchestration doc reviewed the PR independently; the orchestrator
reconciled their findings into the numbered list below.

Fix or answer each finding with a reason. Change only what the findings
need. Don't push: the orchestrator does.

When you're done:
1. Commit the fixes as the project's commit convention says, and leave the
   tree clean.
2. Write your response to <folder>/response.md. Its first line is
   `# Response`; then one entry per finding, numbered as in the list:
   **fixed** (what changed, and the commit) or **answered** (the reason).
   End with "Left over": anything else you found, or "None."
3. If a fix changes what the PR description says, write the whole new
   description to <folder>/pr.md, first line `# <title>`.
```

## Reviewer

This prompt reviews a project with jig installed. For jig's own PRs from a
jig checkout, use [Running a review in jig's README](https://github.com/mbell-nzl/jig/blob/main/README.md#running-a-review).

Result `stdout.txt` when the command prints only the final message (as
`claude -p` does), or the file it writes the message to (as with
`codex exec -o <folder>/review.md`); pattern `^## Review: (APPROVE|CHANGES)`.
After the prompt, `stdin.md` holds the PR's title and description, then the
brief.

```text
You are the reviewer. Read <the installed reviewer:
.claude/agents/reviewer.md or .codex/agents/reviewer.toml> and follow it.
Review PR #<n>: branch <branch>, base <default branch>. You are in a
detached worktree at its head, <sha>.
Task <task>: "<title>". Done when: "<criteria>". Risk: <level>. Written by
<the builder's model>.
You are running on <model>, effort <effort>.
Profiles: <the profiles AGENTS.md names, such as code, test-adequacy>.
Round <r>.
The PR's title and description follow this prompt, then the brief.
Review arrangement: <the orchestration doc's actual reviewers, models and
streams, including whether a fresh same-model fallback is in use and why>.
Each reviewer works independently; you won't see the others' reviews.
```

In a later round, append the previous round's list and the fix session's
response.

## The reconciled list

```markdown
## Round <r>: findings to fix or answer

<One line per reviewer named in the orchestration doc: reviewer, model and
verdict.>

1. **<severity>** · `<file:line>` · raised by <reviewer names; if only one, checked:
   what you ran or read>. <The problem.> Fix: <the move>.

Answered by the orchestrator: <each finding you checked and didn't list,
with the reason>.
For <the person>: <each disagreement or decision, with the reviewers' views and your
pick>.
```

## Posting a round

Post each comment once with `post-once.sh`: each review, then the list.
After the fix: its response, and `gh pr edit <n> --body-file <file>` when it
wrote a new description. A review comment:

````markdown
## Review: <model>, round <r>: <APPROVE or CHANGES>

Independent review of head `<sha>`, started by the orchestrator (<model>)
in a fresh session that didn't see the other reviewers' findings.

<the review, unchanged>

<details><summary>Exact prompt</summary>

```text
<the prompt>
```

Stdin: the PR's title and description, then <brief path>.
</details>
````
