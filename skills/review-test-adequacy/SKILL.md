---
name: review-test-adequacy
description: The reviewer's test-adequacy profile - would these tests fail if the change were wrong? Use only when running the test-adequacy review profile on a pull request as the jig reviewer; not for writing tests.
disable-model-invocation: true
---

# Test-adequacy review profile

**The question.** Would these tests fail if the change were wrong?

This profile covers every behaviour change in production code and every
changed test or test-data file, in every lane.

Read the tests before the implementation. They show what the author thinks
the change does.

Then read [build's Testing section](../build/SKILL.md#testing), the shared
rules for coverage and test quality. Apply those rules to the changed tests
and check that nothing the change touches has lost coverage. The checks below
add what is specific to reviewing.

## 1. A test for every claim

For each behaviour the change claims, name the test that pins it, by file and
test name. Claims come from the "done when", each item in the PR description,
and each new branch, refusal, error and output in the diff.

A missing test or one at the wrong level is a finding under build's rules.
For example, "the command refuses to run without a config file" needs a test
that runs the command in a directory with no config file. A unit test of the
config loader doesn't prove it.

## 2. Both sides of every condition

Apply build's two-sided coverage rule to each added or altered condition.
Positive-only evidence is a finding. Name the missing state and judge gaps
in surrounding cases by risk.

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

Apply build's assertion and mock rules. For a finding, name the broken
behaviour a loose assertion would miss, the internal detail a test depends
on, or the real dependency contract a double contradicts. Check that the PR
explains changed golden output.

## 5. No weakened tests

Apply build's rule for changed expectations to the test diff and PR
description. Unexplained weakening is a major finding. For an intentional
behaviour change, name the PR claim that justifies the changed test.

## 6. Tests that can be trusted

Apply build's isolation, determinism and naming rules. Name the state or
timing dependence in a finding. A test that cannot fail standing in for a
claim is a finding, even when it passes every run.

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
