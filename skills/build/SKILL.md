---
name: build
description: Use when implementing one task, feature or fix. Not for questions, reviews or planning.
---

# Build

## Stay within the task

Read the project's `AGENTS.md`, task criteria, any brief and named sources
before editing. Identify the promised behaviours, risk level and
required checks. Keep one task in one PR; ask for a split if it won't fit.
When an unsettled product or design decision blocks you, stop and ask in
the project's way as early as you see it coming. Put discoveries outside
the task under "Left over".

## Testing

Map each promised behaviour to a named test that fails when its rule is
removed. Test claims at their level: drive the system for a system claim.
Wiring and configuration with no behaviour of their own need no separate
test; test the behaviour they enable.

At a cheap public boundary, write one failing test, observe the intended
failure, implement enough to pass, then repeat. Avoid writing all tests
before any code. Skip red/green for wiring and configuration.

- Assert what callers can observe: output, exit status, errors, readable
  state and effects at system boundaries. Tests should survive changes to
  private helpers and internal call order.
- Derive specific expected values from requirements or hand-checked
  examples, independently of the code under test or a mock. Assert the real
  code's result; checking only a constant, a mock or data the test built
  itself proves no behaviour. "Not nil" alone rarely pins a behaviour.
- Mock only system boundaries; prefer real components where cheap. Check
  doubles against real responses, docs, types or a contract test so their
  behaviour cannot drift from the dependency.
- Cover both sides of conditions, refusals, flags and guards. Choose nearby
  error, empty-input, boundary, existing-state and concurrency cases by risk.
- Name tests for the behaviour and isolate their state. Control time and
  randomness; avoid sleeps for synchronisation and dependence on test
  order, the network or the developer's machine. Follow the project's
  parallel-test rules.
- Never weaken or delete a test to get green; fix the code or report the
  failure. When the promised behaviour changes, explain any deleted cases,
  looser assertions, skips or wider tolerances against that change. Read
  and explain changed golden-file diffs.

For high-risk work, read [mutation-sweep.md](mutation-sweep.md) and complete
its bounded sweep: one temporary mutation per behaviour-bearing change,
outside tracked files, with a test for every survivor.

## Check and report

Run targeted tests while working. Commit using the project's convention
and leave the tree clean. After the last commit, run the full required
checks once and wait for each to finish. If a failure needs a fix, fix it,
commit and run the full checks again. A command that didn't finish didn't
pass.

Write the PR description with what changed and why, `What to read first:`,
the risk level, each command and its last output line, and decisions and
deviations. Report only evidence observed in this session; report failures
as failures, and say which checks could not run and why. Use a `Left over`
section as the report's last section, with one bullet per discovered task,
or `None.`.

Leave merging, pushing to `main` and force-pushing to the person.

## With fid

Treat Assured-lane work as high-risk.

Run the full checks through `fid check` with your hold after the last
commit. When blocked, park with `fid park --waiting "<question>"` using
your hold. Under the loop, follow its prompt for the executable, hold,
report path and answers file.
