# Starting the orchestration doc

Read this when the project has no `docs/orchestration.md`, or when the
person changes one of its standing rules.

The orchestration doc holds the standing rules that are the person's to
set: what they delegate, how sessions run and how they want reports. The
run log holds what happened.

1. Draft the doc from the template below, using what the person has told
   you and the project's files. Ask for what's missing one question at a
   time. Write "none" under Delegations until the person grants one, with
   its date, scope and prefix in their words.
2. Add `.orchestration/` to the project's `.gitignore`: the run log,
   sessions, worktrees and watcher output stay out of git.
3. Commit both on a branch, open a PR and give the person its merge
   command, as catch-up says. A later change to a standing rule goes the
   same way.

Done when the person has merged the PR.

## Template

```markdown
# Orchestration

How <person> and the orchestrator run <project>. The orchestrator reads
this at the start of every session. It changes only through a PR <person>
merges.

## Who decides

<Person> approves each epic and merges high-risk work. Approvals, waivers,
lane reductions, risk changes and check changes stay with <person>.
When filing a task, the orchestrator raises its lane under the project's
rules; this follows those rules without a delegation from <person>.

## Delegations

<One entry per delegation, oldest first. Mark one that ends "ended
<YYYY-MM-DD>" rather than deleting it.>

- <YYYY-MM-DD>: <what the orchestrator may do for <person>, in their
  words>. Scope: <which work, and until when>. Prefix: "<the text each
  delegated act starts with>".

## Sessions

- Builders: `<command>` (<model>, effort <effort>).
- Reviewers: `<command>` and `<command>`, on models other than the
  builder's. When none is available: <the fallback>.
- At most <n> sessions at once beside the orchestrator's own: <why>.
- <Anything else about starting sessions: what to say first, what never to
  use.>

## Reports

Reports follow catch-up. Also: <the person's own rules: when to report,
what to lead with, how to weigh options>.

## Project

- Default branch `<name>`; delegated merges use `gh pr merge --merge`.
- CI: <what runs on PRs and on the default branch>. Required PR check
  names: <each pull_request job name, exactly as GitHub reports it, such as
  `quality`>. Required default-branch push check names: <each job name>.
  Pass these names as separate arguments to `merge-when-green.sh` and
  `after-merge.sh` respectively, including gates created after other jobs.
- High-risk work: <what counts>.
- Work found along the way is filed in: <where>.
- This machine: <what a session needs to push, fetch or run checks>.
```
