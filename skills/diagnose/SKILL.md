---
name: diagnose
description: Use when something is broken, failing, flaky or unexpectedly slow. Find the cause and prove the fix. Not for new features.
---

# Diagnose

Read [build](../build/SKILL.md) for task scope, testing rules and required
checks. For performance regressions, read [performance.md](performance.md)
before starting the loop.

1. **Get a red loop.** State expected and observed behaviour. Build one
   fast, repeatable command that exercises the real path and checks the
   reported symptom. Run it and record the command and failure. Mask
   secrets in all recorded commands and output. If it fails only some of
   the time, read [flaky-tests.md](flaky-tests.md) and raise the reproduction
   rate before stopping. Confirm the failure recurs; no hypothesis before
   this signal exists. If you cannot get it, clean up as in step 5 and stop
   with what you tried and the missing access or evidence needed to
   reproduce.
2. **Shrink it.** Remove inputs, steps, callers and configuration one at
   a time, rerunning after each cut. Keep cuts that preserve the failure.
   Finish when every remaining part is needed to reproduce it.
3. **Test one hypothesis.** Trace the failing value or state through
   callers and boundaries, using recent changes and working cases as
   evidence. State one hypothesis and its predicted observation before
   probing with the project's debugging tools. Mark each temporary probe
   with a unique tag. Change one factor, record the result, and undo an
   unsuccessful probe before the next. When two predictions fail, write
   down what both assumed and test that directly. If no testable hypothesis
   remains, stop and report the hypotheses, their results and the evidence
   you would need, as in step 1. Finish with evidence explaining the cause
   and why the symptom surfaced where it did.
4. **Fix the cause.** Turn the reduced case into a regression test under
   build's testing rules. Fix the first fault in the failing path. If the
   triggering state is legitimate, handle it where it breaks; otherwise
   trace and fix what produced it. Finish when the regression test passes
   with the fix and catches the original fault.
5. **Close the loop.** Remove temporary instrumentation before verifying.
   Rerun the original, unreduced case and complete build's checks. If the
   original case still fails, resume diagnosis or report the work as
   blocked with the remaining evidence. Keep reproduction files until
   their last use, then remove task-created scratch files. Report the cause,
   why the symptom surfaced where it did, evidence, fix and regression test.
   Done when the original case and build's checks pass, those results are
   recorded, a search for the probe tags finds nothing, and `git status`
   shows only the fix and its test.

## With fid

Start from the failed check's receipt: run `fid show <task>` and read the
check's last output lines. Put a bug outside the current task under
"Left over" for the loop to file.
