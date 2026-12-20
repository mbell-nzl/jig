# Brief: review-models (jig v0.1.2)

kauri asked on 2026-12-20 for the Assured separate review to run on its own
model and actor. Mark wants kauri's primary review on `openai/gpt-6.3-astra`
and its separate review on `openai/gpt-6.2-sol`. Models come and go, so
each review's model must be a setting, not a code change. fid's own copy of
the loop gets the same change afterwards, as a fid task that copies this
one, so write it as the reference. This is one PR, written by gpt-6.1-sol
and reviewed by GPT-6.3 Astra.

Read first:

- `loops/loop.py`: the main loop's actors, models, peek and claim;
  `agent_settings`, `agent` and `record_review`;
- `loops/README.md`, the settings table and the text under it;
- `loops/selftest.py` and `loops/selftest_stubs.py`;
- in fid (`/home/mark/projects/fid`): `internal/doneeval/reviews.go`
  (`DueReview`: fid serves a task's primary stream until it is satisfied,
  then its separate stream, so one stream per task is due at a time) and
  `internal/reviewrecord/admission.go` (a separate round needs a session
  different from every primary round; the same actor is allowed).

## The problem

The loop peeks and claims every review as `LOOP_REVIEWER_ACTOR` with
`LOOP_REVIEWER_MODEL`, and launches `LOOP_REVIEWER_COMMAND`. A wrapper that
swaps the model for the separate stream gets the round recorded under the
reviewer's model, which is wrong. fid uses each round's recorded model to
say "no other-model review" to the person approving.

## What to build

- **Four new settings**, each falling back to the reviewer's when unset:
  `LOOP_SEPARATE_REVIEWER_ACTOR`, `LOOP_SEPARATE_REVIEWER_MODEL`,
  `LOOP_SEPARATE_REVIEWER_COMMAND` and `LOOP_SEPARATE_REVIEWER_USAGE`. With
  none of them set, the loop behaves exactly as it does today.
- **Startup checks.** The separate settings are checked with the other
  roles' before any fid call, including the rule that a `codex` usage format
  needs `--json` in its command. The separate actor must differ from the
  builder and the judge; it may equal the reviewer.
- **Claiming.** The loop still peeks review work as the reviewer. When the
  peeked review's stream is `separate`, it claims with the separate actor
  and model, launches the separate command with the separate usage format,
  heartbeats, records the round and records usage as the separate actor and
  model. The reviewer prompt and `agent()`'s separate-context filtering stay
  as they are.
- **No silent swaps.** After claiming, the loop checks that the claimed work
  is the same task, hand-off and stream it peeked, and stops with an error
  otherwise, as it does today when the role changes.
- **Restarts.** A loop restarted while the separate actor holds a separate
  review treats that hold the way it treats the reviewer's held review
  today. Find out what that is, match it, and say in the PR what it is.
- **Self-test.** Cover: (1) nothing set: both streams claimed and recorded
  as the reviewer, as today; (2) all four set: the primary review as the
  reviewer with the reviewer's model and command, and the separate review
  claimed, launched, recorded and usage-recorded as the separate actor with
  its model and command; (3) startup refuses a separate actor equal to the
  builder or the judge, and a `codex` separate command without `--json`;
  (4) a claim whose stream differs from the peek stops the loop.
- **README.** Add the four settings to the table, and a short example with
  the primary review on one model and the separate review on another.

Out of scope: how many reviews Assured work needs (fid decides that), and
the builder's and judge's settings.

## Done when

The four settings work as above, leaving them unset changes nothing, the
self-test covers the four cases and passes, and the README documents the
settings.
