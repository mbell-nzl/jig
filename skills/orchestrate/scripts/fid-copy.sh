#!/bin/sh
# Usage: fid-copy.sh <dir> [command [arg...]]
#
# With fid. Run from the project's checkout. Every call makes a fresh copy
# in <dir>/repo; <dir> must not exist, and no part of its path may be a link.
# Refuses while the ledger is being written. The command runs in
# <dir>/repo, with fid's user config and cache in <dir> (so no backup reaches
# the real target), a gh that refuses (so nothing reaches GitHub) and pushes
# disabled. Give paths in the command as absolute paths. Use it to rehearse
# a new fid or a batch of the person's commands, or to read the ledger
# without touching it. For several commands, pass one shell script that
# runs them in order. Needs git and python3. Remove <dir> when done.
# Exit: the command's status; 1 if the copy failed; 2 usage.
set -u

# Git's environment overrides -C, including the clone's config and index.
# Re-exec before the first git call, and keep the command isolated too.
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
[ $# -ge 1 ] || usage
dir=$1
shift
stop() { echo "no copy: $*"; exit 1; }

dir=$(python3 -I - "$dir" <<'PY'
import pathlib, sys
p = pathlib.Path(sys.argv[1]).absolute()
if any(x.is_symlink() for x in (p, *p.parents)):
    sys.exit("copy path contains a link")
if p.exists():
    sys.exit("copy path exists; choose a fresh directory")
print(p)
PY
) || stop "choose a new directory without links"
root=$(git rev-parse --show-toplevel) || stop "not in a git checkout"
common=$(git rev-parse --path-format=absolute --git-common-dir) || stop "git 2.31 or later is needed"
[ -d "$common/fid" ] || stop "no fid ledger in $common"
[ ! -e "$common/fid/write.lock" ] || stop "the ledger is being written; try again once no loop or fid command is running"
mkdir -p "$(dirname "$dir")" && mkdir "$dir" || stop "couldn't create a fresh $dir"
mkdir "$dir/config" "$dir/cache" "$dir/bin" || stop "couldn't create isolated config"
git clone -q --no-hardlinks "$root" "$dir/repo" || stop "git clone failed"
# Clone invents origin refs from local branches. Replace them with the
# source's remote refs, including symbolic refs such as origin/HEAD.
python3 -I - "$root" "$dir/repo" <<'PY' || stop "couldn't reproduce the source's remote refs"
import subprocess, sys
source, copy = sys.argv[1:]
def git(repo, *args):
    return subprocess.check_output(["git", "-C", repo, *args], text=True).strip()
def refs(repo):
    return dict(line.split(" ", 1) for line in git(repo, "for-each-ref",
                "--format=%(refname) %(objectname) %(symref)", "refs/remotes/").splitlines())
expected = refs(source)
head = subprocess.run(["git", "-C", source, "symbolic-ref", "-q", "refs/remotes/origin/HEAD"],
                      capture_output=True, text=True)
if head.returncode not in (0, 1) or head.returncode == 0 and "refs/remotes/origin/HEAD" not in expected:
    sys.exit("source origin/HEAD does not resolve")
for ref in refs(copy):
    git(copy, "update-ref", "--no-deref", "-d", ref)
git(copy, "fetch", "-q", source, "+refs/remotes/*:refs/remotes/*")
for ref, value in expected.items():
    oid, _, target = value.partition(" ")
    if target:
        git(copy, "symbolic-ref", ref, target)
if refs(copy) != expected:
    sys.exit("remote refs differ from the source")
PY
git -C "$dir/repo" remote set-url --push origin /pushes-are-disabled-in-a-ledger-copy || stop "couldn't disable pushes"
cp -Rp "$common/fid" "$dir/repo/.git/fid" || stop "couldn't copy the ledger"
python3 -I - "$dir/repo" <<'PY' || stop "copied ledger contains a link outside the copy"
import os, pathlib, sys
copy = pathlib.Path(sys.argv[1]).resolve()
ledger = copy / ".git/fid"
seen = set()
def unreadable(error):
    raise error
for directory, dirs, files in os.walk(ledger, followlinks=True, onerror=unreadable):
    for path in (pathlib.Path(directory), *(pathlib.Path(directory) / n for n in dirs + files)):
        if path.is_symlink() and not path.resolve().is_relative_to(copy):
            sys.exit(f"ledger link escapes the copy: {path}")
    resolved = pathlib.Path(directory).resolve()
    if resolved in seen:
        dirs[:] = []
    seen.add(resolved)
PY
printf '#!/bin/sh\necho "gh is disabled in this ledger copy" >&2\nexit 1\n' > "$dir/bin/gh" || stop "couldn't disable gh"
chmod +x "$dir/bin/gh" || stop "couldn't disable gh"
[ ! -L "$dir/repo/.git" ] && [ ! -L "$dir/repo/.git/config" ] &&
  [ "$(git -C "$dir/repo" rev-parse --path-format=absolute --git-common-dir)" != "$common" ] &&
  [ "$(git -C "$dir/repo" remote get-url --push origin)" = /pushes-are-disabled-in-a-ledger-copy ] &&
  [ -d "$dir/config" ] && [ ! -L "$dir/config" ] || stop "copy isolation failed"
echo "ledger copy in $dir/repo"

[ $# -gt 0 ] || exit 0
base=$(cd "$dir" && pwd) || exit 1
cd "$base/repo" || exit 1
XDG_CONFIG_HOME=$base/config XDG_CACHE_HOME=$base/cache PATH=$base/bin:$PATH exec "$@"
