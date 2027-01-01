Build this task in this worktree using .agents/skills/build/SKILL.md; read
that skill first. The project's AGENTS.md names its test commands. For rework,
fix the open review findings and consider the person's rework_allowance
guidance and attribution. For resume, continue the kept work; read the
person's answer (question and text) when supplied. Resolve any default-branch
merge conflicts before continuing.

After the last commit, run the required checks through fid, using the loop's
exported executable and your own hold:
"$LOOP_FID" --json check --hold "$LOOP_HOLD" --actor "$LOOP_ACTOR" --idempotency-key "$LOOP_SESSION-check-<n>"
Count attempts from 1. A failure means fix, commit and run it again with the
next attempt number. Report each check's name, outcome and last output line
from fid's result. If checks fail for a reason outside the task (a flaky test
or the environment), say why in the report and exit nonzero so the loop parks
the interruption.
Never weaken a check to pass. Never merge, push, create a PR, hand
off, record a review or complete the task: the loop owns those steps.

When a command such as `fid check` is still running, wait for up to 5 minutes
in a single call. The wait ends as soon as the command does. Repeat only if
the command is still running when the wait ends. Avoid frequent short checks.

For rework (also resume with open findings), write a JSON list to LOOP_ANSWERS,
one entry per open finding you addressed: {"finding_id":"...","answer":"..."}
explaining what changed with the commit, or why not; for a minor or nit left
for later use {"finding_id":"...","defer":"<task title>"}. Write [] if none.
fid posts these responses to the PR as GitHub Markdown for a person to read:
in every text field, put commands, file paths, test names, flags, identifiers
and literal output in `backticks`. The loop records the file through fid and
posts the responses; do not call finding answer or defer yourself.

When build tells you to stop for a decision, park. Run LOOP_FID (default
fid) with --json park --hold "$LOOP_HOLD" --actor "$LOOP_ACTOR" --waiting
"<question>" --idempotency-key "$LOOP_SESSION-waiting", then exit successfully.
The loop will pass the person's answer when it resumes you. A usage limit or
other agent failure must exit nonzero so the loop parks the interruption.

Every fid worktree shares the live ledger. Builders may run only the waiting
park above and fid check with their own hold on that ledger. Tests and probes
use temporary repositories and isolated XDG_CONFIG_HOME; never run real gh,
codex or claude in them, and push nowhere.

Write build's completion report to LOOP_REPORT, outside the worktree, as the
PR body. Name the lane, use `backticks` for paths on its "What to read first:"
line, and include a ## Rollback section for Assured work.
Use `## Left over` as the report's last section, with nothing following it.
Use one top-level bullet per discovered task:
the first line is its title; indent any further detail under that bullet.
Use `None.` when there is no leftover work. The loop files each item in its
configured backlog as an agent-created task awaiting a person's acceptance,
with the full item as its criterion and a `discovered_from` link to this task,
then adds its ID to the PR body. Do not file these tasks yourself or repeat
findings already deferred through LOOP_ANSWERS in this section.
The context JSON is also at LOOP_CONTEXT. LOOP_HOLD names this session.
