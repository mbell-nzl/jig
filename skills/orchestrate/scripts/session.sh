#!/bin/sh
# Usage: session.sh <dir> <result> <pattern> <command> [arg...]
#
# Runs one fresh agent session in the current directory, with <dir>/stdin.md
# on its standard input and its output in <dir>/stdout.txt and
# <dir>/stderr.txt. The session counts only if the command exits 0 and
# <dir>/<result> starts with a line matching the extended regular expression
# <pattern>; <dir>/status then says "ok", and otherwise "failed: <why>".
# A rerun skips a session whose status is ok, and first moves an earlier
# attempt's files to <dir>/attempt-<n>/.
# Exit: 0 ok, 1 failed, 2 usage or no stdin.md.
set -u

usage() { awk 'NR > 1 && /^#/ { sub(/^# ?/, ""); print; next } NR > 1 { exit }' "$0" >&2; exit 2; }
[ $# -ge 4 ] || usage
dir=$1 result=$2 pattern=$3
shift 3

[ -s "$dir/stdin.md" ] || { echo "no $dir/stdin.md: write the session's prompt there first" >&2; exit 2; }
if [ "$(cat "$dir/status" 2>/dev/null)" = ok ]; then
  echo "ok (already): $dir"
  exit 0
fi

if [ -e "$dir/status" ]; then
  n=1
  while [ -e "$dir/attempt-$n" ]; do n=$((n + 1)); done
  mkdir "$dir/attempt-$n" || exit 1
  for f in "$dir"/* "$dir"/.[!.]*; do
    [ -e "$f" ] || continue
    case ${f##*/} in stdin.md | attempt-*) ;; *) mv "$f" "$dir/attempt-$n/" || exit 1 ;; esac
  done
  echo "kept the earlier attempt in $dir/attempt-$n"
fi

echo running > "$dir/status"
"$@" < "$dir/stdin.md" > "$dir/stdout.txt" 2> "$dir/stderr.txt"
rc=$?

if [ "$rc" -ne 0 ]; then
  why="exit $rc"
elif [ ! -s "$dir/$result" ]; then
  why="no $result"
elif ! head -n 1 "$dir/$result" | grep -Eq -- "$pattern"; then
  why="$result starts with an unexpected line"
else
  echo ok > "$dir/status"
  echo "ok: $dir"
  exit 0
fi
echo "failed: $why" > "$dir/status"
echo "failed: $dir: $why"
tail -n 5 "$dir/stderr.txt"
exit 1
