#!/bin/sh
# Usage: fid-loop.sh [--when-approved] [--at <commit>] <worktree> <epic>
#
# With fid. Run from the project's main checkout. Runs the project's loop,
# loops/loop.py, for one epic in its own build worktree, creating the
# worktree from origin/HEAD if it doesn't exist yet. --when-approved first
# waits for the person's `fid epic approve` of <epic>.
# --at refuses if the wrapper's fetch moves origin/HEAD past the commit
# whose CI passed, or if the main checkout is not clean at that commit.
# An existing path must be the top of another registered worktree of this
# repository. The review worktree (LOOP_REVIEW_WORKTREE, or <worktree>-review)
# must also be a distinct registered worktree; creates it if absent.
# Needs fid, gh and python3.
# Sets LOOP_EPIC, and
# LOOP_GH_REPO from gh unless it is set; every other LOOP_* setting comes
# from the environment. The loop's output goes to
# .orchestration/out/loop-<epic>-<time>.log, whose last lines are printed.
# ORCH_POLL sets the seconds between approval reads (default 60); ORCH_WAIT
# sets the most reads (default 720).
# Exit: the loop's exit status; 1 if the loop couldn't start; 2 usage.
set -u

# Git settings must not redirect either worktree or the loop's git calls.
if [ "${1:-}" != --git-isolated ]; then
  exec python3 -I - "$0" "$@" 3<&0 <<'PY'
import os, sys
environment = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
os.dup2(3, 0)
os.close(3)
os.execve("/bin/sh", ["sh", sys.argv[1], "--git-isolated", *sys.argv[2:]], environment)
PY
fi
shift

usage() { awk 'NR > 1 && /^#/ { sub(/^# ?/, ""); print; next } NR > 1 { exit }' "$0" >&2; exit 2; }
when_approved= expected=
while [ $# -gt 0 ]; do
  case $1 in
    --when-approved) when_approved=1; shift ;;
    --at) [ $# -ge 2 ] && [ -n "$2" ] || usage; expected=$2; shift 2 ;;
    -*) usage ;;
    *) break ;;
  esac
done
[ $# -eq 2 ] || usage
worktree=$1 epic=$2
case $epic in '' | *[!A-Za-z0-9-]*) usage ;; esac
stop() { echo "loop not started: $*"; exit 1; }
root=$(git rev-parse --show-toplevel) || stop "not in a git checkout"
[ -f "$root/loops/loop.py" ] || stop "no loops/loop.py in $root"
scripts=$(CDPATH= cd "$(dirname "$0")" && pwd) || exit 1
common=$(git rev-parse --path-format=absolute --git-common-dir) || exit 1
case $worktree in /*) ;; *) worktree=$root/$worktree ;; esac
validate_worktree() {
  candidate=$(CDPATH= cd "$1" && pwd -P) || stop "couldn't open $1"
  top=$(git -C "$candidate" rev-parse --show-toplevel) || stop "not a worktree: $1"
  [ "$top" = "$candidate" ] || stop "$1 is not the top of a worktree"
  [ "$(git -C "$candidate" rev-parse --path-format=absolute --git-common-dir)" = "$common" ] || stop "$1 belongs to another repository"
  registered=$(git -C "$root" worktree list --porcelain) || exit 1
  printf '%s\n' "$registered" | grep -Fx "worktree $candidate" > /dev/null || stop "$1 is not registered"
  main=$(printf '%s\n' "$registered" | sed -n '1s/^worktree //p')
  [ "$candidate" != "$main" ] && [ "$candidate" != "$root" ] || stop "choose a worktree other than the main checkout"
}
review=${LOOP_REVIEW_WORKTREE:-$worktree-review}
case $review in /*) ;; *) stop "LOOP_REVIEW_WORKTREE must be absolute" ;; esac
for path in "$worktree" "$review"; do
  if [ -e "$path" ] || [ -L "$path" ]; then validate_worktree "$path"; fi
done

if [ -n "$when_approved" ]; then
  reads=0
  while :; do
    out=$(fid show "$epic" --json) || stop "fid show failed while checking $epic's approval"
    approval=$(printf '%s\n' "$out" | python3 -I "$scripts/fid-approval.py" epic_approval "$epic") || stop "couldn't read $epic's approval"
    [ "${approval%% *}" != current ] || break
    reads=$((reads + 1))
    [ "$reads" -lt "${ORCH_WAIT:-720}" ] || stop "$epic isn't approved yet; start this again to keep waiting"
    sleep "${ORCH_POLL:-60}"
  done
  echo "$epic approved at ${approval#* }"
fi

# The loop never fetches: it reads the local origin/<default>.
git -C "$root" fetch -q origin || stop "git fetch failed"
if [ -n "$expected" ]; then
  [ "$(git -C "$root" rev-parse origin/HEAD)" = "$expected" ] || stop "origin/HEAD moved on from $expected during the fetch"
  status=$(git -C "$root" status --porcelain --untracked-files=all) || stop "couldn't read main checkout status"
  [ "$(git -C "$root" rev-parse HEAD)" = "$expected" ] && [ -z "$status" ] || stop "main checkout is no longer clean at $expected"
fi
if [ ! -d "$worktree" ]; then
  git -C "$root" worktree add -q --detach "$worktree" origin/HEAD || stop "couldn't create $worktree"
fi
validate_worktree "$worktree"
worktree=$candidate
if [ ! -d "$review" ]; then
  git -C "$root" worktree add -q --detach "$review" origin/HEAD || stop "couldn't create $review"
fi
validate_worktree "$review"
[ "$candidate" != "$worktree" ] || stop "build and review worktrees must differ"
LOOP_REVIEW_WORKTREE=$candidate
export LOOP_REVIEW_WORKTREE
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
