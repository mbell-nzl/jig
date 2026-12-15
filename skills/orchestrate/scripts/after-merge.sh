#!/bin/sh
# Usage: after-merge.sh [--fid <task>] [--loop <worktree> <epic>] <owner/repo> <pr>
#
# Run from the project's main checkout. Waits for the pull request to merge,
# then for all CI runs on the merge commit to finish, with at least one
# success, then fetches and fast-forwards the clean checkout to that exact
# commit. Stops if the base branch moved on. When the merge
# changed loops/, it stops before the fast-forward: restart any loop by hand.
# With fid: pass --fid only for a merge the person approved; it checks the
# current approval came first. --loop restarts the epic's loop with
# fid-loop.sh. Read fid show afterwards to confirm completion, even on exit
# 0. Needs gh, and fid and python3 for the fid steps.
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
scripts=$(CDPATH= cd "$(dirname "$0")" && pwd) || exit 1

reads=0
while :; do
  line=$(gh pr view "$pr" --repo "$repo" --json state,mergeCommit,mergedAt,baseRefName \
    --jq '"\(.state) \(.mergeCommit.oid // "-") \(.mergedAt // "-") \(.baseRefName)"') || stop "couldn't read #$pr"
  set -- $line
  [ $# -eq 4 ] || stop "unexpected reply for #$pr: $line"
  state=$1 commit=$2 merged_at=$3 base=$4
  case $state in
    MERGED) [ "$commit" != - ] || stop "merge has no commit yet"; break ;;
    CLOSED) stop "#$pr was closed without merging" ;;
  esac
  reads=$((reads + 1))
  [ "$reads" -lt "${ORCH_WAIT:-2880}" ] || stop "#$pr isn't merged yet; start this watcher again to keep waiting"
  sleep "$poll"
done
echo "#$pr merged at $commit ($merged_at)"

if [ -n "$task" ]; then
  out=$(fid show "$task" --json) || stop "fid show failed while checking $task's approval"
  approval=$(printf '%s\n' "$out" | python3 -I "$scripts/fid-approval.py" approval "$task") || stop "couldn't read $task's approval"
  currency=${approval%% *} approved=${approval#* }
  first=$(printf '%s\n%s\n' "$approved" "$merged_at" | sort | head -n 1)
  if [ "$currency" != current ]; then
    echo "NO CURRENT APPROVAL of $task ($currency): tell the person"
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
  runs=$(gh run list --repo "$repo" --commit "$commit" --limit 1000 --json status,conclusion,name \
    --jq '.[] | "\(.status // "-") \(.conclusion // "-") \(.name)"') ||
    stop "couldn't read CI runs for $commit"
  [ "$(printf '%s\n' "$runs" | sed '/^$/d' | wc -l)" -lt 1000 ] || stop "too many CI runs to verify all of them"
  failed=$(printf '%s\n' "$runs" | sh "$scripts/ci-state.sh" runs); ci_state=$?
  [ "$ci_state" -ne 3 ] || stop "CI failed on $commit: $failed"
  reads=$((reads + 1))
  if [ "$ci_state" -eq 2 ]; then
    [ "$reads" -lt "${ORCH_WAIT:-240}" ] || stop "CI is still running on $commit"
  elif [ "$ci_state" -eq 0 ]; then
    break
  else
    [ "$reads" -lt "${ORCH_WAIT:-20}" ] || stop "no successful CI runs yet on $commit"
  fi
  sleep "$poll"
done
echo "CI passed on $commit"

git -C "$root" fetch -q origin || stop "git fetch failed"
[ "$(git -C "$root" rev-parse "origin/$base")" = "$commit" ] || stop "origin/$base moved on from $commit; check its CI before restarting"
if ! git -C "$root" diff --quiet HEAD "$commit" -- loops/; then
  stop "the merge changed loops/: the checkout isn't fast-forwarded. Once no loop is running, run 'git merge --ff-only origin/$base' and restart the loop by hand"
fi
branch=$(git -C "$root" symbolic-ref -q --short HEAD)
if [ "$branch" = "$base" ] && [ -z "$(git -C "$root" status --porcelain)" ]; then
  git -C "$root" merge -q --ff-only "$commit" || stop "the fast-forward to $commit failed"
  echo "fast-forwarded to $(git -C "$root" rev-parse --short HEAD)"
else
  stop "checkout not fast-forwarded: it is on ${branch:-a detached head}, not $base, or has changes"
fi
[ "$(git -C "$root" rev-parse HEAD)" = "$commit" ] && [ -z "$(git -C "$root" status --porcelain)" ] || stop "checkout changed after the fast-forward"

[ -n "$worktree" ] || exit 0
exec sh "$scripts/fid-loop.sh" --at "$commit" "$worktree" "$epic"
