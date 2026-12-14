#!/bin/sh
# Usage: merge-when-green.sh <owner/repo> <pr> <reviewed-head> <--merge|--squash|--rebase> <prefix>
#
# A merge the person has delegated. Waits for the checks on the pull
# request's head to finish, then merges only if the head is still
# <reviewed-head> and every check passed (success, neutral or skipped),
# pinning the merge to that head. <prefix> names the delegation: it is the
# merge commit's body (not with --rebase) and starts a comment on the PR.
# Check the delegation's other terms before running this. Needs gh.
# ORCH_POLL sets the seconds between reads (default 30); ORCH_WAIT sets the
# most reads per wait (default 20 for checks to appear, 240 to finish).
# Exit: 0 merged, 1 not merged (the reason is printed), 2 usage.
set -u

usage() { awk 'NR > 1 && /^#/ { sub(/^# ?/, ""); print; next } NR > 1 { exit }' "$0" >&2; exit 2; }
[ $# -eq 5 ] || usage
repo=$1 pr=$2 sha=$3 method=$4 prefix=$5
case $method in --merge | --squash | --rebase) ;; *) usage ;; esac
[ -n "$prefix" ] || usage
stop() { echo "not merged: $*"; exit 1; }
poll=${ORCH_POLL:-30}

# One line for the head, then "<STATE> <name>" per check, where STATE is
# PENDING until the check finishes. An unknown state counts as a failure.
checks_jq='.headRefOid, (.statusCheckRollup[] | (if .__typename == "StatusContext" then (if .state == "PENDING" or .state == "EXPECTED" then "PENDING" else (.state // "UNKNOWN") end) elif .status == "COMPLETED" then (.conclusion // "UNKNOWN") else "PENDING" end) + " " + (.name // .context // "unnamed"))'

reads=0
while :; do
  out=$(gh pr view "$pr" --repo "$repo" --json headRefOid,statusCheckRollup --jq "$checks_jq") ||
    stop "couldn't read #$pr"
  head=$(printf '%s\n' "$out" | head -n 1)
  [ "$head" = "$sha" ] || stop "#$pr's head is now ${head:-unknown}, not the reviewed $sha"
  checks=$(printf '%s\n' "$out" | sed '1d;/^$/d')
  reads=$((reads + 1))
  if [ -z "$checks" ]; then
    [ "$reads" -lt "${ORCH_WAIT:-20}" ] || stop "no checks have run on $sha"
  elif printf '%s\n' "$checks" | grep -q '^PENDING '; then
    [ "$reads" -lt "${ORCH_WAIT:-240}" ] || stop "checks are still running on $sha"
  else
    break
  fi
  sleep "$poll"
done

failed=$(printf '%s\n' "$checks" | grep -Ev '^(SUCCESS|NEUTRAL|SKIPPED) ' | tr '\n' ';')
[ -z "$failed" ] || stop "checks didn't pass on $sha: ${failed%;}"

if [ "$method" = --rebase ]; then
  gh pr merge "$pr" --repo "$repo" "$method" --match-head-commit "$sha" || stop "gh pr merge failed"
else
  gh pr merge "$pr" --repo "$repo" "$method" --match-head-commit "$sha" --body "$prefix" || stop "gh pr merge failed"
fi
merged=$(gh pr view "$pr" --repo "$repo" --json mergeCommit --jq '.mergeCommit.oid // "unknown"')
echo "merged #$pr at $merged, pinned to $sha"
gh pr comment "$pr" --repo "$repo" \
  --body "$prefix Merged at $merged, pinned to the reviewed head $sha once its checks passed." > /dev/null ||
  echo "warning: the PR comment naming the delegation failed; post it by hand"
