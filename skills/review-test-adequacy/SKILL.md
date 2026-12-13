---
name: review-test-adequacy
description: The reviewer's test-adequacy profile - would these tests fail if the change were wrong? Use only when running the test-adequacy review profile on a pull request as the jig reviewer; not for writing tests.
disable-model-invocation: true
---

# Test-adequacy review profile

**The question.** Would these tests fail if the change were wrong? Tests are
adequate when every behaviour the change claims has a test that fails without
it, and nothing the change touches has lost coverage. Green tests that would
also pass on broken code are not evidence.

This profile covers every behaviour change in production code and every
changed test or test-data file, in every lane.

Read the tests before the implementation. They show what the author thinks
the change does.

## 1. A test for every claim

For each behaviour the change claims, name the test that pins it, by file and
test name. Claims come from the "done when", each item in the PR description,
and each new branch, refusal, error and output in the diff.

- A claimed behaviour with no test is a finding.
- The test works at the level of the claim. A claim about the system needs a
  test that drives the system. "The command refuses to run without a config
  file" needs a test that runs the command, through the CLI or its
  integration harness, in a directory with no config file. A unit test of the
  config loader doesn't prove it.
- Wiring or configuration with no behaviour of its own doesn't need a test of
  its own. The behaviour it enables does.

## 2. Both sides of every condition

For each condition, refusal, flag or guard the change adds or alters, there
are tests for the state that triggers it and for the state that doesn't. A
refusal never shown to allow, or a feature never shown to stay off, has
positive-only evidence. That's a finding.

Then look at the cases around it: error paths, empty or missing input,
boundaries, a first run against existing state, and concurrent use where the
change touches shared state. Judge by risk. Not every function needs every
case.

## 3. Probe: would a test fail?

Answer by experiment, not by reading. Whenever you can run tests, probes are
required. Pick the one to three places in the change whose failure would
matter most: usually the "done when", a refusal or a write. First run the
narrowest test command that covers them, and see it pass. Then, for each:

1. copy the file to a temp dir;
2. make one small wrong change: invert a condition, drop a negation, swap `&&`
   and `||`, return early, skip a write, change a constant;
3. run the same test command;
4. restore the file from the copy, and check with `git diff --stat` that it's
   back.

If the change fixes a bug, one probe undoes the fix: put the production code's
behaviour back as it was on the base branch, keeping anything the new tests
need to compile, and run the new tests. The new test must fail. If it passes,
it doesn't guard the bug it was written for.

A probe counts as caught only when a test's assertion fails. A build failure,
a setup error or an unrelated failure is inconclusive: adjust the probe so it
builds and run it again, or report it as inconclusive. A probe the tests don't
catch is a finding: name the test case that's missing. Report every probe, caught or not. If you can't run tests, say so,
mark the probes not run, and judge the tests by reading. Say that the
judgement is unproven.

## 4. Assertions on what can be observed

- Tests assert what a caller or user can observe: output, exit status,
  returned errors, files and stored state. Not private functions, internal
  call order or how often a mock was called.
- Assertions are specific: the exact error, value or state. "No error" or
  "not nil" alone doesn't pin a behaviour.
- Fakes and mocks only at system boundaries: network, clock, external
  services. Prefer the real thing where it's cheap, such as a git repo or a
  database file in a temp dir.
- A changed golden file needs its diff explained. Regenerating golden output
  without reading it hides regressions.

## 5. No weakened tests

A deleted test, a removed table row, a looser assertion, a new skip, a wider
tolerance or rewritten golden output must be explained in the PR description.
Unexplained weakening is a major finding. A test changed to match a behaviour
change the PR claims is fine; say which claim it matches.

## 6. Tests that can be trusted

- Deterministic: no sleeps for synchronisation, and no dependence on the
  clock, map or test order, the network, or the developer's machine (home
  directory, global git config, files left from an earlier run).
- Independent: each test sets up its own state, such as a temp dir, and
  shares no mutable state with others. Tests run in parallel where the project
  says they should.
- Names read as a statement of the behaviour.
- A test that can never fail (it asserts a constant, or tests the mock) is a
  finding.

## Severity guide

- **major (blocks merge)**: a claimed behaviour (the "done when", a refusal, a
  guard, data written) with no test that would catch it breaking; a probe on
  such a behaviour that no test catches; a bug fix whose new test passes
  without the fix; positive-only tests for a refusal or guard; unexplained
  weakening; a test that can't fail standing in for a claim.
- **minor (fix or answer)**: a missing edge case for lower-risk behaviour; a
  vague assertion; a test that depends on timing or machine state but hasn't
  failed yet; a name that doesn't say what's tested.
- **nit (optional)**: test style the project's conventions don't settle.
