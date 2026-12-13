# Bounded mutation sweep

Read this for high-risk work. List the behaviour-bearing changes, then
choose one small wrong edit for each: invert a guard, return the wrong
value or skip a write. Each edit should break a promised behaviour.

1. Make an untracked copy of the current task tree in a temporary
   directory, including uncommitted changes, new tests, fixtures and the
   project commands it needs. Mutate only that copy, never tracked files.
   Keep tests isolated from live services and project state.
2. Run the narrowest tests covering the chosen behaviour in that copy and
   see them pass before changing anything. If the baseline fails, resolve
   or report it before probing.
3. Apply one mutation and run the same tests. It is caught only when an
   assertion fails because of the broken behaviour. A compile, setup or
   unrelated failure is inconclusive: correct the probe and rerun, or
   report why it could not be completed.
4. Restore the copy before the next mutation. For every survivor, add a
   test in the task branch, refresh the copy and show that the test passes
   on correct code and fails against the mutation. Commit the added tests
   before the final full checks.

In the PR description, record one result per change: mutation, test command
and last output line, and caught, survived or inconclusive. Report any
unresolved survivor or inconclusive probe as a gap; it is not evidence of
adequate tests.
