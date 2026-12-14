#!/bin/sh
# Usage: fid-copy.sh <dir> [command [arg...]]
#
# With fid. Run from the project's checkout. The first call clones the
# project into <dir>/repo and copies its fid ledger there; it refuses while
# the ledger is being written. Each call with a command runs it in
# <dir>/repo, with fid's user config and cache in <dir> (so no backup reaches
# the real target), a gh that refuses (so nothing reaches GitHub) and pushes
# disabled. Give paths in the command as absolute paths. Use it to rehearse
# a new fid or a batch of the person's commands, or to read the ledger
# without touching it. Remove <dir> when done.
# Exit: the command's status; 1 if the copy failed; 2 usage.
set -u

usage() { awk 'NR > 1 && /^#/ { sub(/^# ?/, ""); print; next } NR > 1 { exit }' "$0" >&2; exit 2; }
[ $# -ge 1 ] || usage
dir=$1
shift
stop() { echo "no copy: $*"; exit 1; }

if [ ! -d "$dir/repo" ]; then
  [ ! -e "$dir" ] || [ -z "$(ls -A "$dir")" ] || stop "$dir exists and holds no ledger copy; choose a new directory"
  root=$(git rev-parse --show-toplevel) || stop "not in a git checkout"
  common=$(git rev-parse --path-format=absolute --git-common-dir) || stop "git 2.31 or later is needed"
  [ -d "$common/fid" ] || stop "no fid ledger in $common"
  [ ! -e "$common/fid/write.lock" ] || stop "the ledger is being written; try again once no loop or fid command is running"
  mkdir -p "$dir/config" "$dir/cache" "$dir/bin" || stop "couldn't create $dir"
  git clone -q "$root" "$dir/repo" || stop "git clone failed"
  # The copy's origin/* refs match the checkout's, not its local branches.
  git -C "$dir/repo" fetch -q "$root" '+refs/remotes/origin/*:refs/remotes/origin/*' || stop "couldn't copy origin's refs"
  git -C "$dir/repo" remote set-url --push origin /pushes-are-disabled-in-a-ledger-copy
  cp -Rp "$common/fid" "$dir/repo/.git/fid" || stop "couldn't copy the ledger"
  printf '#!/bin/sh\necho "gh is disabled in this ledger copy" >&2\nexit 1\n' > "$dir/bin/gh"
  chmod +x "$dir/bin/gh"
  echo "ledger copy in $dir/repo"
fi

[ $# -gt 0 ] || exit 0
base=$(cd "$dir" && pwd) || exit 1
cd "$base/repo" || exit 1
XDG_CONFIG_HOME=$base/config XDG_CACHE_HOME=$base/cache PATH=$base/bin:$PATH exec "$@"
