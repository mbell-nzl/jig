#!/bin/sh
# Usage: merge-when-green.sh <owner/repo> <pr> <reviewed-head> <--merge|--squash|--rebase> <prefix> <required-check>... -- <precondition> [arg...]
#
# A merge the person has delegated. Waits for the checks on the pull
# request's head to finish, then merges only if the head is still
# <reviewed-head>, every check and workflow run finished without failure,
# and each named check and at least one run succeeded. Take the required
# names from the orchestration doc. Refuses draft PRs. Runs the precondition
# command immediately before requesting the merge; a failure stops it.
# Pins the merge to that head. <prefix> names the delegation: it is the
# merge commit's body (not with --rebase) and starts a comment on the PR.
# The command must recheck the delegation's terms. Needs gh.
# ORCH_POLL sets the seconds between reads (default 30); ORCH_WAIT sets the
# most reads per wait (default 20 for checks to appear, 240 to finish).
# Exit: 0 confirmed merged, 1 stopped or requested but not confirmed, 2 usage.
set -uf

usage() { awk 'NR > 1 && /^#/ { sub(/^# ?/, ""); print; next } NR > 1 { exit }' "$0" >&2; exit 2; }
[ $# -ge 8 ] || usage
repo=$1 pr=$2 sha=$3 method=$4 prefix=$5
shift 5
required=
while [ $# -gt 0 ] && [ "$1" != -- ]; do
  [ -n "$1" ] || usage
  required="${required}${required:+
}$1"
  shift
done
[ -n "$required" ] && [ $# -ge 2 ] || usage
shift
case $method in --merge | --squash | --rebase) ;; *) usage ;; esac
[ -n "$prefix" ] || usage
stop() { echo "not merged: $*"; exit 1; }
poll=${ORCH_POLL:-30}

scripts=$(CDPATH= cd "$(dirname "$0")" && pwd) || exit 1
checks_jq='.headRefOid, (.statusCheckRollup[] | "\(.__typename // "-") \(.status // "-") \(.conclusion // "-") \(.state // "-") \(.name // .context // "unnamed")")'
check_required() (
  IFS='
'
  set -- $required
  printf '%s\n' "$checks" | sh "$scripts/ci-state.sh" checks "$@"
)
check_pr() {
  current=$(gh pr view "$pr" --repo "$repo" --json headRefOid,isDraft --jq '"\(.headRefOid) \(.isDraft)"') || stop "couldn't read #$pr's draft state"
  [ "$current" = "$sha false" ] || stop "#$pr is draft or its head is no longer the reviewed $sha"
}

reads=0
while :; do
  out=$(gh pr view "$pr" --repo "$repo" --json headRefOid,statusCheckRollup --jq "$checks_jq") ||
    stop "couldn't read #$pr"
  head=$(printf '%s\n' "$out" | head -n 1)
  [ "$head" = "$sha" ] || stop "#$pr's head is now ${head:-unknown}, not the reviewed $sha"
  checks=$(printf '%s\n' "$out" | sed '1d;/^$/d')
  runs=$(gh run list --repo "$repo" --commit "$sha" --limit 1000 --json status,conclusion \
    --jq '.[] | "\(.status // "-") \(.conclusion // "-")"') || stop "couldn't read CI runs for $sha"
  [ "$(printf '%s\n' "$runs" | sed '/^$/d' | wc -l)" -lt 1000 ] || stop "too many CI runs to verify all of them"
  check_pr
  bad=$(check_required); check_state=$?
  [ "$check_state" -ne 3 ] || stop "checks didn't pass on $sha: $bad"
  bad=$(printf '%s\n' "$runs" | sh "$scripts/ci-state.sh" runs); run_state=$?
  [ "$run_state" -ne 3 ] || stop "CI didn't pass on $sha: $bad"
  reads=$((reads + 1))
  if [ "$check_state" -eq 2 ] || [ "$run_state" -eq 2 ]; then
    [ "$reads" -lt "${ORCH_WAIT:-240}" ] || stop "checks are still running on $sha"
  elif [ "$check_state" -eq 0 ] && [ "$run_state" -eq 0 ]; then
    break
  else
    [ "$reads" -lt "${ORCH_WAIT:-20}" ] || stop "no successful CI yet on $sha"
  fi
  sleep "$poll"
done

"$@" || stop "the precondition command refused the merge"
check_pr

if [ "$method" = --rebase ]; then
  gh pr merge "$pr" --repo "$repo" "$method" --match-head-commit "$sha" || stop "gh pr merge failed"
else
  gh pr merge "$pr" --repo "$repo" "$method" --match-head-commit "$sha" --body "$prefix" || stop "gh pr merge failed"
fi
line=$(gh pr view "$pr" --repo "$repo" --json state,mergeCommit \
  --jq '"\(.state) \(.mergeCommit.oid // "-")"') || {
    echo "merge requested, not confirmed: couldn't read #$pr"; exit 1;
  }
state=${line%% *} merged=${line#* }
if [ "$state" != MERGED ] || [ -z "$merged" ] || [ "$merged" = - ] || [ "$merged" = "$line" ]; then
  echo "merge requested, not confirmed: #$pr is $line"
  exit 1
fi
echo "merged #$pr at $merged, pinned to $sha"
gh pr comment "$pr" --repo "$repo" \
  --body "$prefix Merged at $merged, pinned to the reviewed head $sha once its checks passed." > /dev/null ||
  echo "warning: the PR comment naming the delegation failed; post it by hand"
