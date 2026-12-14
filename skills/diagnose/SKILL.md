---
name: diagnose
description: Use when something is broken, failing, flaky or unexpectedly slow. Find the cause and prove the fix. Not for new features.
---

# Diagnose

Read [build](../build/SKILL.md) for task scope, testing rules and required
checks. Before step 1, read [flaky-tests.md](flaky-tests.md) for known
intermittent or suite-only failures, and [performance.md](performance.md)
for performance regressions.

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
   probing with the project's debugging tools. Mark every temporary probe
   with one tag unique to this task, such as `DEBUG-a4f2`. Change one
   factor, record the result, and undo an unsuccessful probe before the
   next. When two predictions fail, write down what both assumed and test
   that directly. If no testable hypothesis remains, stop and report the
   hypotheses, their results and the evidence you would need, as in step 1.
   Finish with evidence explaining the cause and why the symptom surfaced
   where it did.
4. **Fix the cause.** Turn the reduced case into a regression test under
   build's testing rules. Fix the first fault in the failing path. If the
   triggering state is legitimate, handle it where it breaks; otherwise
   trace and fix what produced it. Finish when the regression test passes
   with the fix and catches the original fault.
5. **Close the loop.** Remove temporary instrumentation before verifying.
   Rerun the original, unreduced case. If it still fails, return to step 2
   with it. On success, remove task-created scratch files after their last
   use. When you stop or report blocked, remove probes but keep reproduction
   files and name them in the report for the person to keep or delete.
   Report the cause, why the symptom surfaced where it did, evidence, fix
   and regression test. Before committing, check that the task's diff holds
   nothing you created except the fix and its test, and a search for the
   task's probe tag finds nothing. Then follow build's commit, clean-tree
   and final-check steps. Done when the original case and build's checks
   pass and those results are recorded.

## With fid

Start from the failed check's receipt: run `fid show <task>` and read the
check's last output lines. Put a bug outside the current task under
"Left over" for the loop to file.
