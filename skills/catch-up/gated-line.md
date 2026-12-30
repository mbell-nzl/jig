# The gated line

Read this when a report hands the person an approval and a merge together,
and before your next message whenever such a line stopped.

## Build it

```sh
(approval=$(<approval command>) && [ "$(printf '%s\n' "$approval" | wc -l)" -eq 1 ] && printf '%s\n' "$approval" | grep -Fx '<its success line>' && <readiness and judge check> && <head-pinned merge command>)
```

Match the tool's whole documented success line, so neither "Not approved"
nor a line cut short or run on can pass: `grep -Fx` when it is fixed text,
or `grep -Ex` with a pattern for the parts that vary. Leave out `-q`, so the
person sees it. `grep` reads only standard output, so check the line goes
there. An approval cancelled at its prompt can still exit 0, so plain `&&`
doesn't gate the merge.

Recheck the current version and all readiness gates after approval. The
judge check reads the verdict on the version your report names. Stop the
line, saying why, if the version moved, readiness fails, or a required
verdict is missing, sealed, unreadable or does not permit the merge. Pin the
merge to the reviewed head, using the project's merge method.

Without a merge judge, keep the version and readiness checks. For fid
projects using merge commits, use the line from orchestrate's
[handover.md](../orchestrate/handover.md). For squash or rebase, use the
generic form above with the project's method and use the helper's read-only
`check` with the report's original bindings and judge requirement. Keep
the reviewed-head pin and any plan renewal steps.

## After it stops

If the line stops after the approval, read the version and the verdict
again. Open your next message with why the line stopped, and the judge's
view if it has one. Give the merge command on its own, for the person to run
if they still want to merge, only when the version your report named is
still current and you can report the judge's revealed verdict on it or
confirm the judge recorded none. Check readiness again before giving the
merge command. If the version changed, write a fresh
report on the new one instead. If you still can't read the version or the
verdict, say what failed, and keep the PR's status line at "not ready: <what
failed>" until you can.
