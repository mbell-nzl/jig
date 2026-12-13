# jig

The agent kit for fid projects: curated skills, a cross-model reviewer and a
default loop. A jig holds the work and guides the tool, so the same cut comes
out right every time.

The kit is being built during fid's reset (see `RESET.md` in fid). So far it
holds only the reviewer. The install script, the other skills and the loop
come in later tasks.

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

Each folder has a `SOURCES.md`: sources, licences, and what was changed and
why.

### Running a review

Until the install script exists, the session reads the reviewer from this
checkout. Run the command from the project checkout with the PR's branch
checked out and everything committed. The PR title and description go in on
stdin, because a sandboxed reviewer may not reach GitHub.

The prompt, filled in for the PR:

```text
You are the jig reviewer. Read /home/mark/projects/jig/agents/reviewer/AGENT.md and follow it.
Review PR #<n> in this repository: branch <branch>, base main.
Task <id>: "<task>". Done when: "<done when>". Lane: <lane>. Written by <Claude or Codex>.
You are running on <model>, effort <effort>.
Profiles: code, test-adequacy. Round <n>.
The PR title and description are on stdin.
```

For a later round, add the previous review and the author's response to each
finding to the prompt.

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
  claude --add-dir /home/mark/projects/jig --permission-mode auto \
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
