#!/bin/sh
# Usage: after-merge.sh [--fid <task>] [--loop <worktree> <epic>] <owner/repo> <pr>
#
# Run from the project's main checkout. Waits for the pull request to merge,
# then for CI on the merge commit to pass, then fetches and fast-forwards
# the checkout if it is clean and on the PR's base branch. When the merge
# changed loops/, it stops before the fast-forward: restart any loop by hand.
# With fid: --fid <task> checks the person approved <task> before the merge;
# --loop then restarts the epic's loop with fid-loop.sh, which marks the task
# done. Needs gh, and fid for the fid steps.
# ORCH_POLL sets the seconds between reads (default 30); ORCH_WAIT sets the
# most reads per wait (default 2880 for the merge, 20 for CI to appear, 240
# for it to finish).
# Exit: 0 done (or the loop's exit status with --loop), 1 stopped, 2 usage.
set -uf

usage() { awk 'NR > 1 && /^#/ { sub(/^# ?/, ""); print; next } NR > 1 { exit }' "$0" >&2; exit 2; }
task='' worktree='' epic=''
while [ $# -gt 0 ]; do
  case $1 in
    --fid) [ $# -ge 2 ] || usage; task=$2; shift 2 ;;
    --loop) [ $# -ge 3 ] || usage; worktree=$2 epic=$3; shift 3 ;;
    -*) usage ;;
    *) break ;;
  esac
done
[ $# -eq 2 ] || usage
repo=$1 pr=$2
case $task in *[!A-Za-z0-9-]*) usage ;; esac
stop() { echo "stopped: $*"; exit 1; }
poll=${ORCH_POLL:-30}
root=$(git rev-parse --show-toplevel) || stop "not in a git checkout"

reads=0
while :; do
  line=$(gh pr view "$pr" --repo "$repo" --json state,mergeCommit,mergedAt,baseRefName \
    --jq '"\(.state) \(.mergeCommit.oid // "-") \(.mergedAt // "-") \(.baseRefName)"') || stop "couldn't read #$pr"
  set -- $line
  [ $# -eq 4 ] || stop "unexpected reply for #$pr: $line"
  state=$1 commit=$2 merged_at=$3 base=$4
  case $state in
    MERGED) break ;;
    CLOSED) stop "#$pr was closed without merging" ;;
  esac
  reads=$((reads + 1))
  [ "$reads" -lt "${ORCH_WAIT:-2880}" ] || stop "#$pr isn't merged yet; start this watcher again to keep waiting"
  sleep "$poll"
done
echo "#$pr merged at $commit ($merged_at)"

if [ -n "$task" ]; then
  approved=$(fid sql "select decided_at from person_decisions where kind = 'approve' and subject_id = '$task' order by decided_at desc limit 1") ||
    stop "fid sql failed while checking $task's approval"
  approved=$(printf '%s\n' "$approved" | sed -n 's/.*"decided_at":"\([^"]*\)".*/\1/p')
  first=$(printf '%s\n%s\n' "$approved" "$merged_at" | sort | head -n 1)
  if [ -z "$approved" ]; then
    echo "NO APPROVAL of $task is recorded: tell the person"
  elif [ "$approved" = "$merged_at" ]; then
    echo "approval of $task and the merge share a second ($merged_at): order unknown, tell the person"
  elif [ "$first" = "$approved" ]; then
    echo "approval of $task ($approved) came before the merge"
  else
    echo "APPROVAL AFTER MERGE: $task approved $approved, merged $merged_at: tell the person"
  fi
fi

reads=0
while :; do
  runs=$(gh run list --repo "$repo" --commit "$commit" --json status,conclusion,name \
    --jq '.[] | "\(if .status == "completed" then (.conclusion // "unknown") else "pending" end) \(.name)"') ||
    stop "couldn't read CI runs for $commit"
  reads=$((reads + 1))
  if [ -z "$runs" ]; then
    [ "$reads" -lt "${ORCH_WAIT:-20}" ] || stop "no CI runs have started on $commit"
  elif printf '%s\n' "$runs" | grep -q '^pending '; then
    [ "$reads" -lt "${ORCH_WAIT:-240}" ] || stop "CI is still running on $commit"
  else
    break
  fi
  sleep "$poll"
done
failed=$(printf '%s\n' "$runs" | grep -Ev '^(success|neutral|skipped) ' | tr '\n' ';')
[ -z "$failed" ] || stop "CI failed on $commit: ${failed%;}"
echo "CI passed on $commit"

git -C "$root" fetch -q origin || stop "git fetch failed"
if ! git -C "$root" diff --quiet HEAD "origin/$base" -- loops/; then
  stop "the merge changed loops/: the checkout isn't fast-forwarded. Once no loop is running, run 'git merge --ff-only origin/$base' and restart the loop by hand"
fi
branch=$(git -C "$root" symbolic-ref -q --short HEAD)
if [ "$branch" = "$base" ] && [ -z "$(git -C "$root" status --porcelain)" ]; then
  git -C "$root" merge -q --ff-only "origin/$base" || stop "the fast-forward to origin/$base failed"
  echo "fast-forwarded to $(git -C "$root" rev-parse --short HEAD)"
else
  echo "checkout not fast-forwarded: it is on ${branch:-a detached head}, not $base, or has changes"
fi

[ -n "$worktree" ] || exit 0
exec sh "$(dirname "$0")/fid-loop.sh" "$worktree" "$epic"
