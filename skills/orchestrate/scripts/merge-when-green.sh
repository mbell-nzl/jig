#!/bin/sh
# Usage: merge-when-green.sh --until <YYYY-MM-DD> <owner/repo> <pr> <reviewed-head> --merge <prefix> <required-check>... -- <precondition> [arg...]
#
# A merge the person has delegated. Waits for the checks on the pull
# request's head to finish, then merges only if the head is still
# <reviewed-head>, every check and workflow run finished without failure,
# and each named check succeeded in a pull_request run on that head. Take the required
# names from the orchestration doc; each must be nonblank and on one line.
# Run from the project's checkout; the PR must target the default branch
# named by origin/HEAD, and stops if that default changes. Refuses draft PRs and a head shared by
# another open PR. After the comment, runs the precondition, checks the draft
# state, target branch and expiry, then requests the merge; a failure stops it.
# Pins the merge to that head. <prefix> names the delegation: it is the
# merge commit's body and starts a comment posted before requesting the merge.
# --until is the delegation's last local calendar date, inclusive. The command
# must recheck its other terms; ORCH_MERGE_REPO, ORCH_MERGE_PR and ORCH_MERGE_HEAD
# give it this merge's identity. Needs gh.
# ORCH_POLL sets the seconds between reads (default 30); ORCH_WAIT sets the
# most reads per wait (default 20 for checks to appear, 240 to finish).
# Exit: 0 confirmed merged, 1 stopped or requested but not confirmed, 2 usage.
set -uf

usage() { awk 'NR > 1 && /^#/ { sub(/^# ?/, ""); print; next } NR > 1 { exit }' "$0" >&2; exit 2; }
[ $# -ge 10 ] && [ "$1" = --until ] || usage
until=$2
shift 2
printf '%s\n' "$until" | grep -Eq '^[0-9]{4}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$' || usage
repo=$1 pr=$2 sha=$3 method=$4 prefix=$5
shift 5
required=
while [ $# -gt 0 ] && [ "$1" != -- ]; do
  case $1 in *'
'*) usage ;; esac
  printf '%s\n' "$1" | grep -q '[^[:space:]]' || usage
  required="${required}${required:+
}$1"
  shift
done
[ -n "$required" ] && [ $# -ge 2 ] || usage
shift
[ "$method" = --merge ] || usage
[ -n "$prefix" ] || usage
stop() { echo "not merged: $*"; exit 1; }
poll=${ORCH_POLL:-30}

# Use this checkout even when the caller has git overrides set.
for setting in $(env | sed -n 's/^\(GIT_[A-Za-z0-9_]*\)=.*/\1/p'); do
  unset "$setting"
done
scripts=$(CDPATH= cd "$(dirname "$0")" && pwd) || exit 1
default=$(git symbolic-ref --quiet --short refs/remotes/origin/HEAD) || stop "couldn't read the default branch from origin/HEAD"
case $default in origin/?*) default=${default#origin/} ;; *) stop "origin/HEAD must name an origin branch" ;; esac
check_default() {
  current_default=$(git symbolic-ref --quiet --short refs/remotes/origin/HEAD) || stop "couldn't read the default branch from origin/HEAD"
  [ "$current_default" = "origin/$default" ] || stop "the default branch changed from origin/$default to $current_default"
}
checks_jq='.headRefOid, (.statusCheckRollup[] | "\(.__typename // "-") \(.status // "-") \(.conclusion // "-") \(.state // "-") \(.name // .context // "unnamed")")'
check_required() (
  IFS='
'
  set -- $required
  printf '%s\n' "$pr_checks" | sh "$scripts/ci-state.sh" checks "$@"
)
check_expiry() {
  today=$(date +%Y-%m-%d) || stop "couldn't read today's date"
  [ -n "$today" ] && [ "$(printf '%s\n%s\n' "$today" "$until" | sort | head -n 1)" = "$today" ] ||
    stop "the delegation expired after $until"
}
check_pr() {
  current=$(gh pr view "$pr" --repo "$repo" --json headRefOid,isDraft,baseRefName --jq '"\(.headRefOid) \(.isDraft) \(.baseRefName)"') || stop "couldn't read #$pr's head, draft state and target branch"
  check_default
  [ "$current" = "$sha false $default" ] || stop "#$pr is draft, its head is no longer the reviewed $sha, or its target is not the default branch $default"
}

check_expiry
reads=0
while :; do
  out=$(gh pr view "$pr" --repo "$repo" --json headRefOid,statusCheckRollup --jq "$checks_jq") ||
    stop "couldn't read #$pr"
  check_default
  head=$(printf '%s\n' "$out" | head -n 1)
  [ "$head" = "$sha" ] || stop "#$pr's head is now ${head:-unknown}, not the reviewed $sha"
  checks=$(printf '%s\n' "$out" | sed '1d;/^$/d')
  runs=$(gh run list --repo "$repo" --commit "$sha" --limit 1000 --json status,conclusion,event,databaseId \
    --jq '.[] | "\(.status // "-") \(.conclusion // "-") \(.event) \(.databaseId)"') || stop "couldn't read CI runs for $sha"
  [ "$(printf '%s\n' "$runs" | sed '/^$/d' | wc -l)" -lt 1000 ] || stop "too many CI runs to verify all of them"
  check_pr
  bad=$(printf '%s\n' "$checks" | sh "$scripts/ci-state.sh" checks); rollup_state=$?
  [ "$rollup_state" -ne 3 ] || stop "checks didn't pass on $sha: $bad"
  pr_checks=$(printf '%s\n' "$runs" | while read -r status conclusion event id; do
    [ "$event" = pull_request ] || continue
    case $id in '' | *[!0-9]*) exit 1 ;; esac
    gh api --paginate "repos/$repo/actions/runs/$id/jobs" \
      --jq '.jobs[] | "CheckRun \(.status | ascii_upcase) \((.conclusion // "-") | ascii_upcase) - \(.name)"' || exit 1
  done) || stop "couldn't read PR jobs for $sha"
  bad=$(check_required); check_state=$?
  [ "$check_state" -ne 3 ] || stop "checks didn't pass on $sha: $bad"
  bad=$(printf '%s\n' "$runs" | sh "$scripts/ci-state.sh" runs); run_state=$?
  [ "$run_state" -ne 3 ] || stop "CI didn't pass on $sha: $bad"
  reads=$((reads + 1))
  if [ "$rollup_state" -eq 2 ] || [ "$check_state" -eq 2 ] || [ "$run_state" -eq 2 ]; then
    [ "$reads" -lt "${ORCH_WAIT:-240}" ] || stop "checks are still running on $sha"
  elif [ "$rollup_state" -eq 0 ] && [ "$check_state" -eq 0 ] && [ "$run_state" -eq 0 ]; then
    break
  else
    [ "$reads" -lt "${ORCH_WAIT:-20}" ] || stop "no successful CI yet on $sha"
  fi
  sleep "$poll"
done

check_expiry
open=$(gh pr list --repo "$repo" --state open --limit 1000 --json number,headRefOid \
  --jq '.[] | "\(.number) \(.headRefOid)"') || stop "couldn't read open PR heads"
[ "$(printf '%s\n' "$open" | sed '/^$/d' | wc -l)" -lt 1000 ] || stop "too many open PRs to verify their heads"
other=$(printf '%s\n' "$open" | awk -v pr="$pr" -v sha="$sha" '$1 != pr && $2 == sha { print $1; exit }')
[ -z "$other" ] || stop "#$other also has the reviewed head $sha; check its CI separately"
gh pr comment "$pr" --repo "$repo" \
  --body "$prefix Merging under this delegation: #$pr, pinned to the reviewed head $sha once its checks passed." > /dev/null ||
  stop "couldn't post the delegation comment"
ORCH_MERGE_REPO=$repo ORCH_MERGE_PR=$pr ORCH_MERGE_HEAD=$sha "$@" || stop "the precondition command refused the merge"
check_pr
check_expiry
gh pr merge "$pr" --repo "$repo" "$method" --match-head-commit "$sha" --body "$prefix" || stop "gh pr merge failed"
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
