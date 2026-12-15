#!/bin/sh
# Usage: after-merge.sh [--fid <task>] [--loop <worktree> <epic>] <owner/repo> <pr> <required-push-check>...
#
# Run from the project's main checkout. Waits for the pull request to merge,
# then for all CI runs on the merge commit to finish, with at least one
# success and every named check successful in the default branch's push runs,
# then fetches and fast-forwards the clean checkout to that exact commit.
# Refuses a PR targeting any other branch (default is named by origin/HEAD).
# Each check name must be nonblank and on one line. Stops if the default changes
# or the base branch moved on. When the merge changed loops/, it stops before the fast-forward:
# restart any loop by hand.
# With fid: pass --fid only for a merge the person approved; it checks the
# current approval came first. With both flags, the task must belong to the
# loop's epic. --loop restarts it with fid-loop.sh in the watched repository.
# Read fid show afterwards to confirm completion, even on exit
# 0. Needs gh and python3, and fid for the fid steps.
# ORCH_POLL sets the seconds between reads (default 30); ORCH_WAIT sets the
# most reads per wait (default 2880 for the merge, 20 for CI to appear, 240
# for it to finish).
# Exit: 0 done (or the loop's exit status with --loop), 1 stopped, 2 usage.
set -uf

# Keep git settings from redirecting the checkout or the restarted loop.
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
task='' worktree='' epic=''
while [ $# -gt 0 ]; do
  case $1 in
    --fid) [ $# -ge 2 ] && [ -n "$2" ] || usage; task=$2; shift 2 ;;
    --loop) [ $# -ge 3 ] && [ -n "$2" ] && [ -n "$3" ] || usage; worktree=$2 epic=$3; shift 3 ;;
    -*) usage ;;
    *) break ;;
  esac
done
[ $# -ge 3 ] || usage
repo=$1 pr=$2
shift 2
for required in "$@"; do
  case $required in *'
'*) usage ;; esac
  printf '%s\n' "$required" | grep -q '[^[:space:]]' || usage
done
case $task in *[!A-Za-z0-9-]*) usage ;; esac
case $epic in *[!A-Za-z0-9-]*) usage ;; esac
stop() { echo "stopped: $*"; exit 1; }
poll=${ORCH_POLL:-30}
root=$(git rev-parse --show-toplevel) || stop "not in a git checkout"
default=$(git -C "$root" symbolic-ref --quiet --short refs/remotes/origin/HEAD) || stop "couldn't read the default branch from origin/HEAD"
case $default in origin/?*) default=${default#origin/} ;; *) stop "origin/HEAD must name an origin branch" ;; esac
check_default() {
  current_default=$(git -C "$root" symbolic-ref --quiet --short refs/remotes/origin/HEAD) || stop "couldn't read the default branch from origin/HEAD"
  [ "$current_default" = "origin/$default" ] || stop "the default branch changed from origin/$default to $current_default"
}
scripts=$(CDPATH= cd "$(dirname "$0")" && pwd) || exit 1

reads=0
while :; do
  line=$(gh pr view "$pr" --repo "$repo" --json state,mergeCommit,mergedAt,baseRefName \
    --jq '"\(.state) \(.mergeCommit.oid // "-") \(.mergedAt // "-") \(.baseRefName)"') || stop "couldn't read #$pr"
  check_default
  read -r state commit merged_at base <<EOF
$line
EOF
  [ -n "$base" ] || stop "unexpected reply for #$pr: $line"
  [ "$base" = "$default" ] || stop "#$pr targets $base, not the default branch $default"
  case $state in
    MERGED) [ "$commit" != - ] || stop "merge has no commit yet"; break ;;
    CLOSED) stop "#$pr was closed without merging" ;;
  esac
  reads=$((reads + 1))
  [ "$reads" -lt "${ORCH_WAIT:-2880}" ] || stop "#$pr isn't merged yet; start this watcher again to keep waiting"
  sleep "$poll"
done
echo "#$pr merged at $commit ($merged_at)"
head=$(gh pr view "$pr" --repo "$repo" --json headRefOid --jq .headRefOid) || stop "couldn't read #$pr's head"
check_default
[ -n "$head" ] || stop "#$pr has no head"

if [ -n "$task" ]; then
  out=$(fid show "$task" --json) || stop "fid show failed while checking $task's approval"
  approval=$(printf '%s\n' "$out" | python3 -I "$scripts/fid-approval.py" approval "$task" "$repo" "$pr" "$head" "$epic") || stop "couldn't read $task's approval"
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
  runs=$(gh run list --repo "$repo" --commit "$commit" --limit 1000 --json status,conclusion,event,databaseId,headBranch \
    --jq '.[] | "\(.status // "-") \(.conclusion // "-") \(.event) \(.databaseId) \(.headBranch)"') ||
    stop "couldn't read CI runs for $commit"
  [ "$(printf '%s\n' "$runs" | sed '/^$/d' | wc -l)" -lt 1000 ] || stop "too many CI runs to verify all of them"
  failed=$(printf '%s\n' "$runs" | sh "$scripts/ci-state.sh" runs); ci_state=$?
  [ "$ci_state" -ne 3 ] || stop "CI failed on $commit: $failed"
  # A dispatch or another event cannot stand in for the push's gate jobs.
  checks=$(printf '%s\n' "$runs" | while read -r status conclusion event id branch; do
    [ "$event" = push ] && [ "$branch" = "$base" ] || continue
    case $id in '' | *[!0-9]*) exit 1 ;; esac
    gh api --paginate "repos/$repo/actions/runs/$id/jobs" \
      --jq '.jobs[] | "CheckRun \(.status | ascii_upcase) \((.conclusion // "-") | ascii_upcase) - \(.name)"' || exit 1
  done) || stop "couldn't read push jobs for $commit"
  failed=$(printf '%s\n' "$checks" | sh "$scripts/ci-state.sh" checks "$@"); check_state=$?
  [ "$check_state" -ne 3 ] || stop "push checks failed on $commit: $failed"
  reads=$((reads + 1))
  if [ "$ci_state" -eq 2 ] || [ "$check_state" -eq 2 ]; then
    [ "$reads" -lt "${ORCH_WAIT:-240}" ] || stop "CI is still running on $commit"
  elif [ "$ci_state" -eq 0 ] && [ "$check_state" -eq 0 ]; then
    break
  else
    [ "$reads" -lt "${ORCH_WAIT:-20}" ] || stop "no successful CI runs yet on $commit"
  fi
  sleep "$poll"
done
echo "CI passed on $commit"

git -C "$root" fetch -q origin || stop "git fetch failed"
check_default
[ "$(git -C "$root" rev-parse "origin/$base")" = "$commit" ] || stop "origin/$base moved on from $commit; check its CI before restarting"
git -C "$root" diff --quiet "$commit^1" "$commit" -- loops/
merge_loops=$?
[ "$merge_loops" -le 1 ] || stop "couldn't compare the merge commit with its first parent for loops/"
git -C "$root" diff --quiet HEAD "$commit" -- loops/
checkout_loops=$?
[ "$checkout_loops" -le 1 ] || stop "couldn't compare the checkout with the merge commit for loops/"
if [ "$merge_loops" -eq 1 ] || [ "$checkout_loops" -eq 1 ]; then
  stop "the merge changed loops/: the checkout isn't fast-forwarded. Once no loop is running, run 'git merge --ff-only --no-overwrite-ignore origin/$base' and restart the loop by hand"
fi
branch=$(git -C "$root" symbolic-ref -q --short HEAD)
status=$(git -C "$root" status --porcelain --untracked-files=all) || stop "couldn't read checkout status"
if [ "$branch" = "$base" ] && [ -z "$status" ]; then
  git -C "$root" merge -q --ff-only --no-overwrite-ignore "$commit" || stop "the fast-forward to $commit failed"
  echo "fast-forwarded to $(git -C "$root" rev-parse --short HEAD)"
else
  stop "checkout not fast-forwarded: it is on ${branch:-a detached head}, not $base, or has changes"
fi
status=$(git -C "$root" status --porcelain --untracked-files=all) || stop "couldn't read checkout status after the fast-forward"
[ "$(git -C "$root" rev-parse HEAD)" = "$commit" ] && [ -z "$status" ] || stop "checkout changed after the fast-forward"

[ -n "$worktree" ] || exit 0
LOOP_GH_REPO=$repo
export LOOP_GH_REPO
exec sh "$scripts/fid-loop.sh" --at "$commit" "$worktree" "$epic"
