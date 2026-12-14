#!/bin/sh
# Usage: fid-loop.sh [--when-approved] <worktree> <epic>
#
# With fid. Run from the project's main checkout. Runs the project's loop,
# loops/loop.py, for one epic in its own build worktree, creating the
# worktree from origin/HEAD if it doesn't exist yet. --when-approved first
# waits for the person's `fid epic approve` of <epic>. Sets LOOP_EPIC, and
# LOOP_GH_REPO from gh unless it is set; every other LOOP_* setting comes
# from the environment. The loop's output goes to
# .orchestration/out/loop-<epic>-<time>.log, whose last lines are printed.
# ORCH_POLL sets the seconds between approval reads (default 60); ORCH_WAIT
# sets the most reads (default 720).
# Exit: the loop's exit status; 1 if the loop couldn't start; 2 usage.
set -u

usage() { awk 'NR > 1 && /^#/ { sub(/^# ?/, ""); print; next } NR > 1 { exit }' "$0" >&2; exit 2; }
when_approved=
[ "${1:-}" = --when-approved ] && { when_approved=1; shift; }
[ $# -eq 2 ] || usage
worktree=$1 epic=$2
case $epic in '' | *[!A-Za-z0-9-]*) usage ;; esac
stop() { echo "loop not started: $*"; exit 1; }
root=$(git rev-parse --show-toplevel) || stop "not in a git checkout"
[ -f "$root/loops/loop.py" ] || stop "no loops/loop.py in $root"

if [ -n "$when_approved" ]; then
  reads=0
  while :; do
    out=$(fid sql "select decided_at from person_decisions where kind = 'approve-epic' and subject_id = '$epic' limit 1") ||
      stop "fid sql failed while checking $epic's approval"
    approved=$(printf '%s\n' "$out" | sed -n 's/.*"decided_at":"\([^"]*\)".*/\1/p')
    [ -z "$approved" ] || break
    reads=$((reads + 1))
    [ "$reads" -lt "${ORCH_WAIT:-720}" ] || stop "$epic isn't approved yet; start this again to keep waiting"
    sleep "${ORCH_POLL:-60}"
  done
  echo "$epic approved at $approved"
fi

# The loop never fetches: it reads the local origin/<default>.
git -C "$root" fetch -q origin || stop "git fetch failed"
case $worktree in /*) ;; *) worktree=$root/$worktree ;; esac
if [ ! -d "$worktree" ]; then
  git -C "$root" worktree add -q --detach "$worktree" origin/HEAD || stop "couldn't create $worktree"
fi
if [ -z "${LOOP_GH_REPO:-}" ]; then
  LOOP_GH_REPO=$(cd "$root" && gh repo view --json nameWithOwner --jq .nameWithOwner) || stop "set LOOP_GH_REPO"
fi
LOOP_EPIC=$epic
export LOOP_GH_REPO LOOP_EPIC

mkdir -p "$root/.orchestration/out" || stop "couldn't create .orchestration/out"
log=$root/.orchestration/out/loop-$epic-$(date +%Y%m%d-%H%M%S).log
echo "loop for $epic in $worktree; log $log"
(cd "$worktree" && exec python3 "$root/loops/loop.py") > "$log" 2>&1
rc=$?
echo "loop exit $rc"
tail -n 5 "$log"
exit $rc
