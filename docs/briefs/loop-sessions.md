# Brief: loop-sessions (jig v0.1.3)

Two small changes that fid's own loop has already merged, so that agent
sessions use fewer tokens. Mark approved copying both into jig on
2027-01-01. This is one PR, written by gpt-6.2-sol and reviewed by a fresh
gpt-6.2-sol session (review level One in `AGENTS.md`; Mark has asked to keep
GPT-6.3 Astra off jig PRs for now, to save Codex usage).

Read first:

- in fid (`/home/mark/projects/fid`): `git show a13101cc -- loops` (FID-fae134,
  fid #352) and `git show 733d87e7 -- loops` (FID-f4c48f, fid #350);
- `loops/loop.py`, `agent`; `loops/selftest.py`, the test that checks each
  role's context and prompt, and `test_builder_check_guidance`;
- `loops/prompts/builder.md`; `loops/SOURCES.md`, its table and its list of
  differences.

## The problem

- `fid next` replies with a `queue`: every other task it considered and why
  each wasn't chosen. The loop puts that whole reply into every session's
  prompt and context file. No session needs it: each has one selected task.
- Builders check on a long command, such as `fid check`, every few seconds.
  Each check re-reads the whole conversation.

## What to build

1. **Leave the queue out.** In `agent`, work on a copy of the reply without
   its `queue`, for every role: builder, reviewer, separate reviewer and
   judge. Everything else in the reply still reaches the session. The caller's
   reply isn't changed: the loop itself may still read its queue. A reply with
   no `queue` works as before.
2. **Wait in long steps.** Add fid's paragraph to `prompts/builder.md`, after
   the paragraph that tells the builder to run the required checks:

   > When a command such as `fid check` is still running, wait for up to 5
   > minutes in a single call. The wait ends as soon as the command does.
   > Repeat only if the command is still running when the wait ends. Avoid
   > frequent short checks.

3. **Tests.** Take fid's: a queue with a sentinel is in the reply, and neither
   the saved context nor the prompt holds it, for all four roles, while every
   other field is unchanged. Write this test first and watch it fail. Add the
   paragraph's sentences to `test_builder_check_guidance`.
4. **`loops/SOURCES.md`.** Record both fid commits, what was taken and
   anything that differs from fid's version.

Don't change `contract.json`, settings, the other prompts, `skills/` or
`install.sh`. The release note is a separate PR.

## Done when

No session's prompt or context file holds `fid next`'s queue, the builder's
prompt tells it to wait in long steps, tests show both, `sh loops/selftest.sh`
passes, and `loops/SOURCES.md` records the two fid commits.
