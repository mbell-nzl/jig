#!/bin/sh
# Usage: fid-judge.sh <hand-off>
#
# With fid. Prints the merge judge's latest call on <hand-off>, read from the
# ledger with fid sql even while fid keeps it sealed: MERGE, HOLD, or "none"
# when the judge has recorded nothing. Use it only for a merge the person
# delegated, and never show the person a sealed call before their own.
# Exit: 0 only for MERGE, 1 otherwise, 2 usage.
set -u

usage() { awk 'NR > 1 && /^#/ { sub(/^# ?/, ""); print; next } NR > 1 { exit }' "$0" >&2; exit 2; }
[ $# -eq 1 ] || usage
handoff=$1
case $handoff in '' | *[!A-Za-z0-9-]*) usage ;; esac

out=$(fid sql "select json_extract(record_json, '\$.verdict') as verdict from review_rounds where handoff_id = '$handoff' and json_extract(record_json, '\$.stream') = 'judge' order by rowid desc limit 1") ||
  { echo "unknown: fid sql failed"; exit 1; }
verdict=$(printf '%s\n' "$out" | sed -n 's/.*"verdict":"\([^"]*\)".*/\1/p')
echo "${verdict:-none}"
[ "$verdict" = MERGE ]
