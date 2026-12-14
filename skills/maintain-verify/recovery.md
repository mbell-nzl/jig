# Recover a maintenance pass

Read when Doctor or a drive fails, something looks wrong, or a prerequisite
prevents coverage. The edit boundary in `SKILL.md` still applies.

1. Preserve the failed action, output and state as evidence. Clean the
   failed attempt's residue, whether its process exited, wedged or shares
   an instance with later drives. For a shared instance, remove the
   residue without stopping an instance still needed for the pass.
2. Run Doctor again after a failed drive and before driving again. If it
   reports a healthy process but the UI or session is stuck, reset to a
   known state or relaunch, then run Doctor. A healthy process alone does
   not clear a failed interaction.
3. If Doctor failed because the verify skill drifted, repair it within the
   folder and retry once. Restart only what the correction invalidated.
   If that retry fails, report blocked with the failure and evidence.
   Missing tools or access, or a needed product-code change, also block
   affected coverage; report the concrete obstacle.
4. For an unreachable feature or entry point, record the route attempted
   and exact unmet prerequisite, such as auth, entitlement, OS or external
   state. Add an omitted prerequisite to the map, keeping the journey's
   expected result intact. Label it covered-unreachable, never passed;
   the recorded route and prerequisite count as coverage. Tool, access
   and Doctor failures stay blocked under step 3.

Resume only from a healthy known state. On stopping, run the app skill's
Cleanup and check surviving evidence as required by the main pass. Report
any cleanup failure as a blocker, naming the remaining run handles and
the command the person needs to finish teardown.
