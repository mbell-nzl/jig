#!/bin/sh
# Usage: rehearse.sh <base> <head>...
#
# Merges each head, in the order given, onto <base> and the clean heads
# before it, and prints "clean <head>" or "conflict <head>: <files>". A
# conflicting head is left out, so later heads are tried without it. Only
# git's object store changes: no branch, checkout or working tree. Fetch the
# heads first, for example `git fetch origin <branch>`. Needs git 2.38 or later.
# Exit: 0 all clean, 1 a conflict, 2 usage or an unknown commit.
set -u

usage() { awk 'NR > 1 && /^#/ { sub(/^# ?/, ""); print; next } NR > 1 { exit }' "$0" >&2; exit 2; }
[ $# -ge 2 ] || usage
for ref in "$@"; do
  git rev-parse -q --verify "$ref^{commit}" > /dev/null || { echo "unknown commit: $ref" >&2; exit 2; }
done

# commit-tree needs an identity; these commits are never on any branch.
GIT_AUTHOR_NAME=rehearsal GIT_AUTHOR_EMAIL=rehearsal@invalid
GIT_COMMITTER_NAME=rehearsal GIT_COMMITTER_EMAIL=rehearsal@invalid
export GIT_AUTHOR_NAME GIT_AUTHOR_EMAIL GIT_COMMITTER_NAME GIT_COMMITTER_EMAIL

current=$(git rev-parse "$1^{commit}")
shift
rc=0
for ref in "$@"; do
  head=$(git rev-parse "$ref^{commit}")
  if out=$(git merge-tree --write-tree --name-only --no-messages "$current" "$head"); then
    tree=$(printf '%s\n' "$out" | head -n 1)
    current=$(git commit-tree "$tree" -p "$current" -p "$head" -m "rehearsal: $ref") || exit 2
    echo "clean $ref"
  else
    status=$?
    [ "$status" -eq 1 ] || { echo "git merge-tree failed on $ref (exit $status)" >&2; exit 2; }
    files=$(printf '%s\n' "$out" | sed '1d;/^$/d' | sort -u | tr '\n' ' ')
    echo "conflict $ref: ${files% }"
    rc=1
  fi
done
exit $rc
