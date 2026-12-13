# Performance regressions

Read before step 1 for unexpectedly slow work; use it within the main loop.

- Choose the user-visible metric and a representative workload. Use the
  project's existing limit or a known-good comparison to make the command
  detect the regression. If neither establishes what is acceptable, ask
  the person for the target before calling a result a pass.
- Record the command, revision, input size, environment, warm-up and
  sample count. Measure several runs before editing. Keep setup separate
  unless setup time is the reported problem; record both typical results
  and spread so noise is visible.
- Shrink the workload while preserving the slowdown. Use the project's
  profiler, timing or query tools to locate the cost and test the main
  loop's prediction. Remove temporary probes before the final comparison
  so instrumentation does not distort it.

After the fix, run the same measurement command with the same workload,
environment, warm-up and sample count. Also rerun the original workload
if it was reduced. Report before and after values with their units and
spread. Keep a regression test or benchmark under build's testing rules
that detects the original regression. Finish when the original workload
meets the agreed comparison and the regression check catches the old fault.
