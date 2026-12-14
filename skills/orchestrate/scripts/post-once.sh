#!/bin/sh
# Usage: post-once.sh <owner/repo> <pr> <file>
#
# Posts <file> as one comment on the pull request, once. After posting, it
# writes the comment's URL to <file>.posted; while that file exists, a rerun
# posts nothing. Needs gh.
# Exit: 0 posted or already posted, 1 gh failed, 2 usage or nothing to post.
set -u

usage() { awk 'NR > 1 && /^#/ { sub(/^# ?/, ""); print; next } NR > 1 { exit }' "$0" >&2; exit 2; }
[ $# -eq 3 ] || usage
repo=$1 pr=$2 file=$3

[ -s "$file" ] || { echo "nothing to post: $file is missing or empty" >&2; exit 2; }
if [ -s "$file.posted" ]; then
  echo "already posted: $(cat "$file.posted")"
  exit 0
fi
url=$(gh pr comment "$pr" --repo "$repo" --body-file "$file") || { echo "not posted: gh failed" >&2; exit 1; }
printf '%s\n' "${url:-posted; gh printed no URL}" > "$file.posted"
echo "posted: $(cat "$file.posted")"
