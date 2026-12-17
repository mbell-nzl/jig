# jig

jig is Mark's agent kit: the skills, the reviewer and the default loop he
installs into every project by copying. `README.md` says what it holds;
`docs/plan/v0.1.0.md` is the current plan, and `docs/briefs/<item>.md` is
the brief for each item in it.

## How work runs here

1. **One item, one PR, one fresh session.** The orchestrator names the item
   and gives you its brief. If it won't fit one reviewable PR, stop and
   propose a split.
2. **Branch** from an up-to-date `main`, named `v0.1.0-<item>`.
3. **Read the brief, then its "Read first" list,** before writing. Where the
   brief and a source disagree, the brief wins. Where the brief is unclear,
   or the work would change a decision it records, stop and ask in a draft
   PR instead of guessing.
4. **Open the PR.** Its description says:
   - what changed and why;
   - `What to read first:` the files a reviewer should read first;
   - the sources you used and what you took from each;
   - anything you tried and what it showed;
   - decisions and deviations;
   - anything left over.
5. **Review** to match the change. The PR description names the level and
   why; Mark or the orchestrator can raise it.
   - **None:** the change alters nothing an agent or person would do, such
     as a typo, link, placeholder or formatting. Mark reads the diff.
   - **One:** a small change in behaviour, in one skill, script or check,
     that changes no decision in a brief. One reviewer, from the other
     provider than the author when usage allows: GPT-6.3 Astra for a PR
     Claude wrote; for one Codex wrote, a fresh Claude Opus 5.5 session,
     or Astra when Claude usage is short. Codex has the larger allowance,
     so Claude's goes to planning and orchestration first.
   - **Two:** plan items and anything larger. In round 1 of a PR Codex
     wrote, Astra and a fresh Claude Opus 5.5 session review independently.
     Opus replaces gpt-6.1-sol to give one non-OpenAI view (Mark's
     decision, 2026-12-15). Every other round, and every PR Claude wrote,
     uses Astra and gpt-6.1-sol.

   Skills use the `review-skill` profile; code uses `review-code` and
   `review-test-adequacy`. The orchestrator reconciles the reviews into one
   list of findings. Fix each, or answer it with a reason. For when another
   round runs, follow [orchestrate's step 4](skills/orchestrate/SKILL.md#4-review).
6. **Mark merges.** Agents never merge, push to `main` or force-push.

## Writing a kit skill

1. **Works without fid.** The core assumes only git, the project's own
   commands and the harness. fid's steps sit in one section headed
   "With fid", and the skill reads correctly with that section deleted.
2. **One job per skill,** short enough to read in about a minute. Material
   only some runs need goes in a file beside `SKILL.md`, behind a pointer
   that says when to read it.
3. **The description** names when to use the skill and when not to, in
   words a person would type. Keep it short. For skills that may trigger on
   their own, the description is always in context.
4. **Invocation.** Only `plan-work`, `build` and `diagnose` may trigger on
   their own. A person runs every other skill with `/name` in Claude Code
   or `$name` in Codex; a skill or prompt points to its file for the agent
   to read (`../<name>/SKILL.md` from a sibling kit skill). These skills set
   Claude Code's `disable-model-invocation: true` in their frontmatter, plus
   Codex's `agents/openai.yaml` in their folder containing only:

   ```yaml
   policy:
     allow_implicit_invocation: false
   ```
5. **Steps end on a completion criterion** the agent can check. State the
   behaviour you want; a prohibition earns its place only as a hard
   guardrail, paired with what to do instead.
6. **Plain words,** short sentences, no jargon. A rule a check can enforce
   belongs in a check, not in prose. Cut any sentence that doesn't change
   what an agent would do anyway.
7. **One home per rule.** A rule two skills need lives in one, and the
   other points to it. For example, the testing rules live in `build`.
8. **Names** are lowercase and hyphenated and match the folder. Avoid the
   names of the harnesses' built-in skills (`code-review`, `simplify`,
   `security-review`, `run`, `loop`, `skill-creator`, `review-agent`).
9. **People decide.** A skill never has an agent approve, merge, waive a
   check, push to `main` or delete outside its task. It hands those to the
   person, with the exact command when there is one.
10. **`SOURCES.md`** in each folder lists each source with its commit and
    licence, what was taken, what was changed and why, and the real tasks
    the skill has helped on. Prefer MIT, BSD, Apache-2.0 or MPL-2.0
    sources, and check per-skill licences in `anthropics/skills`.
11. **No personal details** beyond Mark's name: no email addresses, tokens
    or private paths other than the documented checkout locations.

## Code in jig

`install.sh` and `loops/` follow the same PR rules. Use only the standard
library or POSIX shell, add no dependency without asking, test observable
behaviour, and report each command you ran with its last output line.
