---
name: diagnose
description: Use when something is broken, failing, flaky or unexpectedly slow. Find the cause and prove the fix. Not for new features.
---

# Diagnose

Read [build](../build/SKILL.md) for task scope, testing rules and required
checks. For intermittent failures, read [flaky-tests.md](flaky-tests.md);
for performance regressions, read [performance.md](performance.md) before
starting the loop.

1. **Get a red loop.** State expected and observed behaviour. Build one
   fast, repeatable command that exercises the real path and checks the
   reported symptom. Run it and record the command and failure; confirm
   the failure recurs. No hypothesis before this signal exists. If you
   cannot get it, stop with what you tried and the missing access or
   evidence needed to reproduce.
2. **Shrink it.** Remove inputs, steps, callers and configuration one at
   a time, rerunning after each cut. Keep cuts that preserve the failure.
   Finish when every remaining part is needed to reproduce it.
3. **Test one hypothesis.** Trace the failing value or state through
   callers and boundaries, using recent changes and working cases as
   evidence. State one hypothesis and its predicted observation before
   probing with the project's debugging tools. Change one factor, record
   the result, and undo an unsuccessful probe before the next. When two
   predictions fail on the same premise, write that premise down and test
   it directly. Finish with evidence explaining the cause and why the
   symptom surfaced where it did.
4. **Fix the cause.** Turn the reduced case into a regression test under
   build's testing rules. Fix the first fault in the failing path. If the
   triggering state is legitimate, handle it where it breaks; otherwise
   trace and fix what produced it. Finish when the regression test passes
   with the fix and catches the original fault.
5. **Close the loop.** Remove your temporary instrumentation and
   task-created scratch files. Rerun the original, unreduced case and
   complete build's checks. Report the cause, evidence, fix and regression
   test, including any unresolved failure. Done when those results are
   recorded and no temporary probes remain.

## With fid

Start from the failed check's receipt: run `fid show <task>` and read the
check's last output lines. Put a bug outside the current task under
"Left over" for the loop to file.
