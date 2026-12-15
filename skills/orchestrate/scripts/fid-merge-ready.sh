#!/bin/sh
# Usage: fid-merge-ready.sh <task> <hand-off>
#
# With fid. Precondition for a delegated merge: the hand-off is current,
# the issue's current lane is Standard or Routine, its PR and head match
# the requested merge, status still lists its merge (the
# done-not-merged state), no hold is listed, and the judge says MERGE.
# Takes ORCH_MERGE_REPO, ORCH_MERGE_PR and ORCH_MERGE_HEAD from
# merge-when-green.sh. Needs fid and python3. Use only within the person's merge delegation;
# fid-judge.sh explains the sealed-call rule.
# Exit: 0 ready, 1 refused, 2 usage.
set -u
usage() { awk 'NR > 1 && /^#/ { sub(/^# ?/, ""); print; next } NR > 1 { exit }' "$0" >&2; exit 2; }
[ $# -eq 2 ] || usage
task=$1 handoff=$2
repo=${ORCH_MERGE_REPO:-} pr=${ORCH_MERGE_PR:-} head=${ORCH_MERGE_HEAD:-}
[ -n "$repo" ] && [ -n "$pr" ] && [ -n "$head" ] || { echo "missing merge identity from merge-when-green.sh"; exit 1; }
case $task:$handoff in *[!A-Za-z0-9:-]* | :* | *:) usage ;; esac
tmp=$(mktemp -d) || exit 1
trap 'rm -rf "$tmp"' EXIT
fid show "$task" --json > "$tmp/show" && fid status --json > "$tmp/status" || exit 1
python3 -I - "$task" "$handoff" "$repo" "$pr" "$head" "$tmp" <<'PY' || exit 1
import json, pathlib, sys
task, handoff, repo, pr, head, directory = sys.argv[1:]
root = pathlib.Path(directory)
show = json.loads((root / "show").read_text())["result"]
status = json.loads((root / "status").read_text())["result"]
if show["issue"]["id"] != task or (show.get("handoff") or {}).get("id") != handoff:
    sys.exit("hand-off is no longer current")
if show["issue"].get("lane") not in ("standard", "routine"):
    sys.exit("lane is outside the merge delegation")
if show["handoff"].get("pr") != f"https://github.com/{repo}/pull/{pr}" or show["handoff"].get("head") != head:
    sys.exit("hand-off does not match this repository, PR and reviewed head")
items = [x for x in status["needs_you"] if (x.get("subject") or {}).get("id") == task]
if any(x["kind"] == "held" for x in items):
    sys.exit("task has a merge hold")
if not any(x["kind"] == "merge" for x in items):
    sys.exit("task is not listed done-not-merged")
PY
sh "$(dirname "$0")/fid-judge.sh" "$handoff"
