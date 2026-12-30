# The gated line

Read this when a report hands the person an approval and a merge together,
and before your next message whenever such a line stopped.

## Build it

```sh
<approval command> | grep -Fx '<its success line>' && <judge check> && <merge command>
```

Match the tool's whole documented success line, so neither "Not approved"
nor a line cut short or run on can pass: `grep -Fx` when it is fixed text,
or `grep -Ex` with a pattern for the parts that vary. Leave out `-q`, so the
person sees it. `grep` reads only standard output, so check the line goes
there. An approval cancelled at its prompt can still exit 0, so plain `&&`
doesn't gate the merge.

The judge check reads the verdict on the version your report names. It
stops the line, saying why, if a newer version has arrived since the report,
and whenever it can't read a verdict: none recorded or revealed yet, a
failed read or output it can't parse.

Without a merge judge, the line still checks the current version and any
other readiness gates. For fid, use the line from orchestrate's
[handover.md](../orchestrate/handover.md).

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
