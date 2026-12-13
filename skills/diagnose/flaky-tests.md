# Flaky tests

Read before step 1 for intermittent or suite-only failures; use it within
the main loop.

- Make a bounded repeat command. Record attempts, failures, seed, test
  order and parallel settings. Preserve the failing setup and raise the
  reproduction rate with controlled scheduling or stress until repeated
  runs expose the same symptom often enough to test predictions. If it
  remains too rare, stop as step 1 says, with the rate and the missing
  evidence.
- If the test passes alone but fails in a suite, replay the failing order
  in a fresh, task-owned test environment. Keep the failing test last and
  remove groups of predecessors to narrow down the polluter. Reset the
  environment before each trial. Confirm the smallest preceding sequence
  plus the failing test fails, while the failing test alone passes. Inspect
  what that sequence leaves behind: files, globals, environment settings,
  database state or unfinished work. Fix ownership or cleanup of polluted
  state. If the failure requires concurrency, preserve that overlap while
  narrowing; a serial pass does not rule it out.
- For timing failures, wait on the actual event, result or ready state.
  Use a bounded wait that reads fresh state and reports what was missing
  on timeout. Extra sleeps and retries can hide the cause; use the observed
  condition instead. When elapsed time is itself the behaviour, control
  the clock or schedule at the project's test boundary.

Return to the main loop with a measured reproduction rate or a failing
sequence. After the fix, repeat the same bounded command and the original
suite setup. Report failures over attempts before and after; one green run
is not proof that a flake is gone.
