#!/bin/sh
# Usage: post-once.sh <owner/repo> <pr> <file>
#
# Posts <file> as one comment on the pull request, once. After posting, it
# writes the comment's URL to <file>.posted. A stable hidden marker, derived
# from repo, PR and the file's absolute path, lets a retry find a comment
# even if gh's response was lost. Keep each round in its own file. Needs gh
# and git. Run only one poster per file at a time.
# Exit: 0 posted or already posted, 1 read/post/record failed, 2 usage.
set -u

usage() { awk 'NR > 1 && /^#/ { sub(/^# ?/, ""); print; next } NR > 1 { exit }' "$0" >&2; exit 2; }
[ $# -eq 3 ] || usage
repo=$1 pr=$2 file=$3

[ -s "$file" ] || { echo "nothing to post: $file is missing or empty" >&2; exit 2; }
if [ -f "$file.posted" ] && [ -s "$file.posted" ]; then
  echo "already posted: $(cat "$file.posted")"
  exit 0
fi
absolute=$(CDPATH= cd "$(dirname "$file")" && printf '%s/%s\n' "$(pwd -P)" "${file##*/}") || exit 1
key=$(printf '%s\n' "$repo" "$pr" "$absolute" | git hash-object --stdin) || exit 1
marker="<!-- orchestrate:$key -->"
comments=$(gh pr view "$pr" --repo "$repo" --json comments \
  --jq '.comments[] | [.url, .body] | @tsv') || { echo "not posted: couldn't read comments" >&2; exit 1; }
url=$(printf '%s\n' "$comments" | awk -v marker="$marker" 'index($0, marker) { print $1; exit }')
if [ -z "$url" ]; then
  body=$(mktemp) || exit 1
  trap 'rm -f "$body"' EXIT
  { cat "$file" && printf '\n%s\n' "$marker"; } > "$body" || exit 1
  url=$(gh pr comment "$pr" --repo "$repo" --body-file "$body") || { echo "not posted: gh failed; retry will look for its marker" >&2; exit 1; }
fi
printf '%s\n' "${url:-posted; gh printed no URL}" > "$file.posted" || { echo "posted but couldn't record $file.posted" >&2; exit 1; }
echo "posted: $(cat "$file.posted")"
