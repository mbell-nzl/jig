#!/bin/sh
# Usage: sh tests/orchestrate_scripts_test.sh
#
# Tests skills/orchestrate/scripts/ against scratch git repositories, with
# stub gh and fid on PATH. Needs only POSIX sh, git 2.38 or later and
# python3; it touches no real repository, ledger or network.
set -u

# Re-exec before any git command, dropping every inherited GIT_* variable.
if [ "${1:-}" != --isolated ]; then
  exec python3 -I - "$0" "$@" <<'PY'
import os, sys
environment = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
environment.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull, GIT_CONFIG_NOSYSTEM="1")
os.execve("/bin/sh", ["sh", sys.argv[1], "--isolated", *sys.argv[2:]], environment)
PY
fi
shift
here=$(cd "$(dirname "$0")/.." && pwd)
S=$here/skills/orchestrate/scripts
T=$(mktemp -d) || exit 1
[ -n "$T" ] || exit 1
T=$(cd "$T" && pwd -P) || exit 1
trap 'rm -rf "$T"' EXIT
case $T in *:*) echo "scratch root contains ':'; choose another TMPDIR" >&2; exit 1 ;; esac
cd "$T" || exit 1
HOME=$T/home
XDG_CONFIG_HOME=$T/config
export HOME XDG_CONFIG_HOME
mkdir -p "$HOME" "$XDG_CONFIG_HOME" "$T/git-bin" || exit 1
# Scripts clear inherited GIT_* settings too. Keep system config out even
# after their re-exec; HOME and XDG_CONFIG_HOME cover global config.
printf '#!/bin/sh\nGIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_SYSTEM=/dev/null exec "%s" "$@"\n' "$(command -v git)" > "$T/git-bin/git"
chmod +x "$T/git-bin/git"
GIT_CEILING_DIRECTORIES=$T
GIT_AUTHOR_NAME=test GIT_AUTHOR_EMAIL=test@invalid GIT_COMMITTER_NAME=test GIT_COMMITTER_EMAIL=test@invalid
export GIT_CEILING_DIRECTORIES GIT_AUTHOR_NAME GIT_AUTHOR_EMAIL GIT_COMMITTER_NAME GIT_COMMITTER_EMAIL
ORCH_POLL=0
export ORCH_POLL

pass=0 fail=0
ok() { pass=$((pass + 1)); }
bad() { fail=$((fail + 1)); echo "FAIL: $*"; }
check() { if eval "$2"; then ok; else bad "$1"; fi; }
has() { grep -q -- "$2" "$1"; }

# Stubs. gh answers each call from $STUB/<cmd>-<subcmd>[-<json fields>].<n>,
# keeping the last answer for later calls; <file>.rc sets its exit status.
# fid answers `fid sql` the same way from $STUB/fid-sql.<n>. Both log their
# arguments, one call per line.
mkdir -p "$T/bin"
cat > "$T/bin/gh" << 'EOF'
#!/bin/sh
key="gh-$1-$2"
prev= jq=
for a in "$@"; do
  [ "$prev" != --json ] || key="$key-$a"
  [ "$prev" != --jq ] || jq=$a
  prev=$a
done
printf '%s\n' "$*" >> "$STUB/gh.log"
case $key in
  gh-pr-view-comments) expected_jq='.comments[] | [.url, .body] | @tsv' ;;
  gh-pr-view-headRefOid,statusCheckRollup) expected_jq='.headRefOid, (.statusCheckRollup[] | "\(.__typename // "-") \(.status // "-") \(.conclusion // "-") \(.state // "-") \(.name // .context // "unnamed")")' ;;
  gh-pr-view-headRefOid,isDraft,baseRefName) expected_jq='"\(.headRefOid) \(.isDraft) \(.baseRefName)"' ;;
  gh-pr-view-state,mergeCommit) expected_jq='"\(.state) \(.mergeCommit.oid // "-")"' ;;
  gh-pr-view-state,mergeCommit,mergedAt,baseRefName) expected_jq='"\(.state) \(.mergeCommit.oid // "-") \(.mergedAt // "-") \(.baseRefName)"' ;;
  gh-pr-view-headRefOid) expected_jq='.headRefOid' ;;
  gh-pr-list-number,headRefOid) expected_jq='.[] | "\(.number) \(.headRefOid)"' ;;
  gh-run-list-status,conclusion,event,databaseId) expected_jq='.[] | "\(.status // "-") \(.conclusion // "-") \(.event) \(.databaseId)"' ;;
  gh-run-list-status,conclusion,event,databaseId,headBranch) expected_jq='.[] | "\(.status // "-") \(.conclusion // "-") \(.event) \(.databaseId) \(.headBranch)"' ;;
  gh-api---paginate) expected_jq='.jobs[] | "CheckRun \(.status | ascii_upcase) \((.conclusion // "-") | ascii_upcase) - \(.name)"' ;;
  gh-repo-view-nameWithOwner) expected_jq='.nameWithOwner' ;;
  gh-pr-merge | gh-pr-comment | fid-*) expected_jq='' ;;
  *) echo "stub gh: unexpected command $key" >&2; exit 99 ;;
esac
[ "$jq" = "$expected_jq" ] || { echo "stub gh: unexpected --jq for $key" >&2; exit 99; }
if [ "$key" = gh-run-list-status,conclusion,event,databaseId ] || [ "$key" = gh-run-list-status,conclusion,event,databaseId,headBranch ]; then
  repo= commit= limit= prev=
  for a in "$@"; do
    case $prev in --repo) repo=$a ;; --commit) commit=$a ;; --limit) limit=$a ;; esac
    prev=$a
  done
  [ "$repo" = o/r ] && [ "$commit" = "$(cat "$STUB/expected-sha")" ] && [ "$limit" = 1000 ] || {
    echo "stub gh: wrong repository, SHA or limit" >&2; exit 99;
  }
fi
if [ "$key" = gh-api---paginate ]; then
  case $3 in repos/o/r/actions/runs/41/jobs | repos/o/r/actions/runs/42/jobs) ;; *) echo "stub gh: wrong run" >&2; exit 99 ;; esac
  run_id=${3%/jobs}
  run_id=${run_id##*/}
  [ ! -e "$STUB/$key-$run_id.1" ] || key=$key-$run_id
fi
if [ "$key" = gh-pr-list-number,headRefOid ]; then
  case " $* " in *' --repo o/r --state open --limit 1000 --json number,headRefOid '*) ;; *) exit 99 ;; esac
fi
n=$(($(cat "$STUB/$key.count" 2>/dev/null || echo 0) + 1))
echo "$n" > "$STUB/$key.count"
while [ "$n" -gt 0 ] && [ ! -e "$STUB/$key.$n" ]; do n=$((n - 1)); done
[ "$n" -gt 0 ] || { echo "stub gh: no answer for $key" >&2; exit 99; }
cat "$STUB/$key.$n"
# An uncertain comment can succeed remotely even when gh returns failure.
if [ "$key" = gh-pr-comment ]; then
  prev=
  for a in "$@"; do
    if [ "$prev" = --body-file ]; then
      cp "$a" "$STUB/comment-body"
      awk 'BEGIN { printf "https://example.invalid/c/1\t" } { printf "%s\\n", $0 } END { printf "\n" }' "$a" > "$STUB/gh-pr-view-comments.1"
    fi
    prev=$a
  done
fi
# Place a hold during a CI poll, before the precondition runs.
if [ -e "$STUB/hold-during-wait" ] && [ "$key" = gh-run-list-status,conclusion,event,databaseId ]; then
  cp "$STUB/hold-during-wait" "$STUB/fid-status.1"
fi
if [ -e "$STUB/hold-during-comment" ] && [ "$key" = gh-pr-comment ]; then
  cp "$STUB/hold-during-comment" "$STUB/fid-status.1"
fi
if [ -e "$STUB/retarget-during-comment" ] && [ "$key" = gh-pr-comment ]; then
  sed 's/ main$/ release/' "$STUB/gh-pr-view-headRefOid,isDraft,baseRefName.1" > "$STUB/retargeted"
  mv "$STUB/retargeted" "$STUB/gh-pr-view-headRefOid,isDraft,baseRefName.1"
fi
if [ -e "$STUB/change-default-$key.$n" ]; then
  git symbolic-ref refs/remotes/origin/HEAD refs/remotes/origin/trunk || exit 99
fi
if [ -e "$STUB/expire-during-comment" ] && [ "$key" = gh-pr-comment ]; then
  echo 2100-01-01 > "$STUB/today"
fi
exit "$(cat "$STUB/$key.$n.rc" 2>/dev/null || echo 0)"
EOF
sed 's/key="gh-\$1-\$2"/key="fid-$1"; [ "$1" != show ] || key="$key-$2"/; s/gh\.log/fid.log/; s/stub gh/stub fid/' "$T/bin/gh" > "$T/bin/fid"
chmod +x "$T/bin/gh" "$T/bin/fid"
PATH=$T/bin:$T/git-bin:$PATH
export PATH
[ "$(command -v gh)" = "$T/bin/gh" ] && [ "$(command -v fid)" = "$T/bin/fid" ] || {
  echo "gh and fid must resolve to the scratch stubs" >&2; exit 1;
}

fresh() { STUB=$T/stub-$1; mkdir -p "$STUB"; : > "$STUB/gh.log"; : > "$STUB/fid.log"; export STUB; }
answer() {
  printf '%s\n' "$3" > "$STUB/$1.$2"
  [ -z "${4:-}" ] || echo "$4" > "$STUB/$1.$2.rc"
  if [ "$1" = gh-pr-view-state,mergeCommit,mergedAt,baseRefName ]; then
    printf '%s\n' "$3" | awk '$1 == "MERGED" { print $2 }' > "$STUB/expected-sha"
    printf 'CheckRun COMPLETED SUCCESS - quality\n' > "$STUB/gh-api---paginate.1"
    printf '%s\n' 1111111111111111111111111111111111111111 > "$STUB/gh-pr-view-headRefOid.1"
  fi
  if [ "$1" = gh-pr-view-headRefOid,statusCheckRollup ]; then
    printf '%s\n' "$3" | sed '1d; /^StatusContext/d' > "$STUB/gh-api---paginate.$2"
  fi
  if [ "$1" = gh-run-list-status,conclusion,event,databaseId ]; then
    printf '%s\n' "$3" | awk 'NF { print $1, $2, "pull_request", 42 }' > "$STUB/$1.$2"
  fi
  if [ "$1" = gh-run-list-status,conclusion,event,databaseId,headBranch ]; then
    printf '%s\n' "$3" | awk 'NF { print $1, $2, "push", 41, "main" }' > "$STUB/$1.$2"
  fi
}

# A project with a bare origin, one commit on main and loops/.
project() {
  git init -q --bare -b main "$T/$1.git"
  git clone -q "$T/$1.git" "$T/$1" 2> /dev/null
  git -C "$T/$1" config user.name test
  git -C "$T/$1" config user.email test@invalid
  mkdir -p "$T/$1/loops"
  printf 'print("stub loop")\n' > "$T/$1/loops/loop.py"
  echo one > "$T/$1/f"
  echo .orchestration/ > "$T/$1/.gitignore"
  git -C "$T/$1" add . && git -C "$T/$1" commit -qm one && git -C "$T/$1" push -q origin main
  git -C "$T/$1" remote set-head origin main
}
# Push a commit to origin/main from a second clone, as a merge would.
upstream() {
  [ -d "$T/$1-up" ] || git clone -q "$T/$1.git" "$T/$1-up"
  git -C "$T/$1-up" pull -q
  printf '%s\n' "$3" > "$T/$1-up/$2"
  git -C "$T/$1-up" add . && git -C "$T/$1-up" commit -qm "change $2" && git -C "$T/$1-up" push -q origin main
  git -C "$T/$1-up" rev-parse HEAD
}

### session.sh
fresh session
d=$T/s1 && mkdir -p "$d"
sh "$S/session.sh" "$d" stdout.txt '^## Review' true > "$T/out" 2>&1
check "session refuses without stdin.md" '[ $? -eq 2 ] && [ ! -e "$d/status" ]'
echo prompt > "$d/stdin.md"
sh "$S/session.sh" "$d" stdout.txt '^## Review: (APPROVE|CHANGES)' sh -c 'cat > /dev/null; echo "## Review: APPROVE"' > "$T/out"
check "session ok when output has the shape" '[ $? -eq 0 ] && [ "$(cat "$d/status")" = ok ] && has "$T/out" "^ok: "'
sh "$S/session.sh" "$d" stdout.txt '^## Review' sh -c "echo RAN > '$T/ran'" > "$T/out"
check "session skips a rerun once ok" '[ $? -eq 0 ] && [ ! -e "$T/ran" ] && has "$T/out" "already"'
d=$T/s2 && mkdir -p "$d" && echo prompt > "$d/stdin.md"
sh "$S/session.sh" "$d" stdout.txt '^## Review' sh -c 'echo "Usage limit reached"; exit 0' > "$T/out"
check "session fails on output of the wrong shape" '[ $? -eq 1 ] && has "$d/status" "unexpected line"'
sh "$S/session.sh" "$d" pr.md '^# ' sh -c "echo '# Title' > '$d/pr.md'; echo partial >&2; exit 1" > "$T/out"
check "session fails on a nonzero exit, keeping the attempt" \
  '[ $? -eq 1 ] && has "$d/status" "exit 1" && has "$d/attempt-1/stdout.txt" "Usage limit" && has "$T/out" partial'
sh "$S/session.sh" "$d" pr.md '^# ' sh -c 'exit 0' > "$T/out"
check "session ignores an earlier attempt's result" '[ $? -eq 1 ] && has "$d/status" "no pr.md" && [ -e "$d/attempt-2/pr.md" ]'
sh "$S/session.sh" "$d" pr.md '^# ' sh -c "read line; echo \"# \$line\" > '$d/pr.md'" > "$T/out"
check "session reruns a failed session with its stdin" '[ $? -eq 0 ] && has "$d/pr.md" "^# prompt"'

project continuation-repo
git -C "$T/continuation-repo" checkout -qb task
d=$T/continuation/build && mkdir -p "$d" && echo original > "$d/stdin.md"
(cd "$T/continuation-repo" && sh "$S/session.sh" "$d" pr.md '^# ' sh -c 'cat > /dev/null; echo partial > partial; git add partial; git commit -qm partial; echo "# Question" > "$1/pr.md"; echo "Which format?" > "$1/question.md"' sh "$d") > "$T/out"
check "builder question is a completed session" '[ $? -eq 0 ] && [ "$(cat "$d/status")" = ok ]'
next=$T/continuation/build-2 && mkdir "$next"
{ cat "$d/stdin.md" "$d/question.md"; echo 'Mark answered: use JSON. The branch holds the earlier commits.'; } > "$next/stdin.md"
(cd "$T/continuation-repo" && sh "$S/session.sh" "$next" pr.md '^# ' sh -c 'cat > "$1/received"; [ "$(git log -1 --format=%s)" = partial ] || exit 1; echo JSON > f; git commit -qam finish; echo "# Implemented" > "$1/pr.md"' sh "$next") > "$T/out"
check "fresh continuation runs with the question and answer" '[ $? -eq 0 ] && [ "$(cat "$next/status")" = ok ] && has "$next/received" "Which format?" && has "$next/received" "Mark answered: use JSON" && has "$next/pr.md" "# Implemented" && has "$d/pr.md" "# Question"'
check "continuation keeps the first builder's commits on the same clean branch" '[ "$(git -C "$T/continuation-repo" symbolic-ref --short HEAD)" = task ] && [ "$(git -C "$T/continuation-repo" rev-list --count main..HEAD)" -eq 2 ] && [ -z "$(git -C "$T/continuation-repo" status --porcelain)" ]'

### post-once.sh
fresh post
echo body > "$T/c.md"
answer gh-pr-comment 1 https://example.invalid/c/1
answer gh-pr-view-comments 1 ''
sh "$S/post-once.sh" o/r 7 "$T/c.md" > "$T/out"
check "post-once posts and records the URL" '[ $? -eq 0 ] && has "$T/c.md.posted" "/c/1" && [ "$(wc -l < "$STUB/gh.log")" -eq 2 ]'
check "post-once passes the repo, PR and marked body" 'has "$STUB/gh.log" "pr comment 7 --repo o/r --body-file" && has "$STUB/comment-body" "<!-- orchestrate:" && has "$STUB/comment-body" "^body"'
sh "$S/post-once.sh" o/r 7 "$T/c.md" > "$T/out"
check "post-once posts nothing the second time" '[ $? -eq 0 ] && [ "$(wc -l < "$STUB/gh.log")" -eq 2 ] && has "$T/out" already'
fresh post-fail
echo body > "$T/c2.md"
answer gh-pr-comment 1 '' 1
answer gh-pr-view-comments 1 ''
sh "$S/post-once.sh" o/r 7 "$T/c2.md" > "$T/out" 2>&1
check "post-once records nothing when gh fails" '[ $? -eq 1 ] && [ ! -e "$T/c2.md.posted" ]'
sh "$S/post-once.sh" o/r 7 "$T/c2.md" > "$T/out"
check "post-once finds a remotely successful post after a lost response" '[ $? -eq 0 ] && has "$T/c2.md.posted" "/c/1" && [ "$(cat "$STUB/gh-pr-comment.count")" -eq 1 ]'
fresh post-record-fail
echo body > "$T/c3.md" && mkdir "$T/c3.md.posted"
answer gh-pr-view-comments 1 ''
answer gh-pr-comment 1 https://example.invalid/c/1
sh "$S/post-once.sh" o/r 7 "$T/c3.md" > "$T/out" 2>&1
check "post-once fails when the local record cannot be written" '[ $? -eq 1 ] && has "$T/out" "couldn.t record"'

### rehearse.sh
git init -q -b main "$T/rh"
( cd "$T/rh" && printf 'a\nb\n' > f && git add f && git commit -qm base &&
  git checkout -qb p1 && printf 'A\nb\n' > f && git commit -qam p1 &&
  git checkout -q main && git checkout -qb p2 && printf 'X\nb\n' > f && git commit -qam p2 &&
  git checkout -q main && git checkout -qb p3 && echo g > g && git add g && git commit -qm p3 && git checkout -q main )
mkdir "$T/system-hooks"
printf '#!/bin/sh\necho ran > "%s"\n' "$T/system-hook-ran" > "$T/system-hooks/post-checkout"
chmod +x "$T/system-hooks/post-checkout"
printf '[core]\n\thooksPath = %s\n' "$T/system-hooks" > "$T/system.gitconfig"
GIT_CONFIG_SYSTEM=$T/system.gitconfig GIT_CONFIG_NOSYSTEM=0 git -C "$T/rh" checkout -q main
check "fixture git calls ignore a system-config post-checkout hook" '[ $? -eq 0 ] && [ ! -e "$T/system-hook-ran" ]'
before=$(git -C "$T/rh" for-each-ref | git hash-object --stdin)
(cd "$T/rh" && sh "$S/rehearse.sh" main p1 p3) > "$T/out"
check "rehearse: clean heads" '[ $? -eq 0 ] && [ "$(cat "$T/out")" = "clean p1
clean p3" ]'
(cd "$T/rh" && sh "$S/rehearse.sh" main p1 p2 p3) > "$T/out"
check "rehearse: a conflict is named and left out" '[ $? -eq 1 ] && [ "$(cat "$T/out")" = "clean p1
conflict p2: f
clean p3" ]'
(cd "$T/rh" && sh "$S/rehearse.sh" main p2 p1) > "$T/out"
check "rehearse: the order decides who conflicts" 'has "$T/out" "^clean p2" && has "$T/out" "^conflict p1: f"'
check "rehearse changes no ref, checkout or file" \
  '[ "$(git -C "$T/rh" for-each-ref | git hash-object --stdin)" = "$before" ] && [ -z "$(git -C "$T/rh" status --porcelain)" ] && [ "$(git -C "$T/rh" symbolic-ref --short HEAD)" = main ]'
(cd "$T/rh" && sh "$S/rehearse.sh" main nope) > "$T/out" 2>&1
check "rehearse refuses an unknown commit" '[ $? -eq 2 ]'

### merge-when-green.sh: gh emits raw fields, never classified states.
project mg
cd "$T/mg" || exit 1
H=1111111111111111111111111111111111111111
K=gh-pr-view-headRefOid,statusCheckRollup
D=gh-pr-view-headRefOid,isDraft,baseRefName
W=gh-run-list-status,conclusion,event,databaseId
ORCH_WAIT=3
export ORCH_WAIT
merge_fixture() {
  answer "$K" 1 "$H
CheckRun COMPLETED SUCCESS - tests"
  echo "$H" > "$STUB/expected-sha"
  answer "$D" 1 "$H false main"
  answer "$W" 1 'completed success'
  answer gh-pr-merge 1 ''
  answer gh-pr-view-state,mergeCommit 1 'MERGED abc123'
  answer gh-pr-comment 1 https://example.invalid/c/2
  answer gh-pr-list-number,headRefOid 1 "9 $H"
}
merge_now() { sh "$S/merge-when-green.sh" --until 2099-12-31 o/r 9 "$H" --merge prefix tests -- true; }
fresh merge-missing-default
merge_fixture
git symbolic-ref --delete refs/remotes/origin/HEAD
merge_now > "$T/out" 2>&1
check "merge refuses unreadable origin/HEAD before any GitHub call" '[ $? -eq 1 ] && has "$T/out" "couldn.t read the default branch" && [ ! -s "$STUB/gh.log" ]'
git remote set-head origin main

project merge-foreign
git -C "$T/merge-foreign" update-ref refs/remotes/origin/release HEAD
git -C "$T/merge-foreign" remote set-head origin release
mkdir "$T/merge-git-bin"
REAL_GIT=$(command -v git)
export REAL_GIT
cat > "$T/merge-git-bin/git" <<'EOF'
#!/bin/sh
if env | grep -q '^GIT_'; then echo 'inherited git setting reached git' >&2; exit 99; fi
exec "$REAL_GIT" "$@"
EOF
chmod +x "$T/merge-git-bin/git"
for target in main release; do
  fresh "merge-foreign-$target"
  merge_fixture
  answer "$D" 1 "$H false $target"
  git_path=$PATH
  [ "$target" != main ] || git_path=$T/merge-git-bin:$PATH
  GIT_DIR=$T/merge-foreign/.git GIT_WORK_TREE=$T/merge-foreign \
    GIT_COMMON_DIR=$T/merge-foreign/.git GIT_INDEX_FILE=$T/merge-foreign/.git/index \
    GIT_OBJECT_DIRECTORY=$T/merge-foreign/.git/objects GIT_CALLER_SENTINEL=poison \
    GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=remote.origin.url GIT_CONFIG_VALUE_0=/nonexistent \
    PATH=$git_path merge_now > "$T/out" 2>&1
  rc=$?
  if [ "$target" = main ]; then
    check "merge drops every inherited git setting before its first git call" '[ $rc -eq 0 ] && has "$STUB/gh.log" "pr merge"'
  else
    check "a foreign GIT_DIR default cannot authorize a non-default merge" '[ $rc -eq 1 ] && has "$T/out" "not the default branch main" && ! has "$STUB/gh.log" "pr merge"'
  fi
done

git update-ref refs/remotes/origin/trunk HEAD
for moment in wait comment precondition; do
  fresh "merge-default-changed-$moment"
  merge_fixture
  case $moment in
    wait)
      answer "$W" 1 'in_progress -'
      answer "$W" 2 'completed success'
      answer "$K" 2 "$H
CheckRun COMPLETED SUCCESS - tests"
      touch "$STUB/change-default-$K.2" ;;
    comment) touch "$STUB/change-default-gh-pr-comment.1" ;;
  esac
  sh "$S/merge-when-green.sh" --until 2099-12-31 o/r 9 "$H" --merge prefix tests -- sh -c '
    echo ran > "$STUB/precondition-ran"
    [ "$1" != precondition ] || git symbolic-ref refs/remotes/origin/HEAD refs/remotes/origin/trunk
  ' sh "$moment" > "$T/out" 2>&1
  rc=$?
  check "merge refuses a default branch changed during $moment" '[ $rc -eq 1 ] && has "$T/out" "default branch changed" && ! has "$STUB/gh.log" "pr merge"'
  if [ "$moment" = wait ]; then
    check "default-change regression reaches the second CI poll" '[ "$(cat "$STUB/$K.count")" -eq 2 ] && [ ! -e "$STUB/precondition-ran" ]'
  else
    check "default-change regression reaches the $moment before the final read" 'has "$STUB/gh.log" "pr comment" && [ -f "$STUB/precondition-ran" ] && [ "$(cat "$STUB/$D.count")" -eq 2 ]'
  fi
  git remote set-head origin main
done

fresh missing-required-check
sh "$S/merge-when-green.sh" --until 2099-12-31 o/r 9 "$H" --merge prefix -- sh -c 'echo ran > "$STUB/precondition-ran"' > "$T/out" 2>&1
check "missing required check refuses with usage before GitHub or a multi-argument precondition" '[ $? -eq 2 ] && has "$T/out" "^Usage: merge-when-green.sh " && [ ! -s "$STUB/gh.log" ] && [ ! -e "$STUB/precondition-ran" ]'
for malformed in empty spaces newline multiline trailing-newline; do
  fresh "merge-check-$malformed"
  merge_fixture
  case $malformed in
    empty) name='' ;;
    spaces) name=' 	 ' ;;
    newline) name='
' ;;
    multiline) name='missing
tests' ;;
    trailing-newline) name='tests
' ;;
  esac
  sh "$S/merge-when-green.sh" --until 2099-12-31 o/r 9 "$H" --merge prefix "$name" -- true > "$T/out" 2>&1
  check "merge refuses a $malformed check argument before GitHub" '[ $? -eq 2 ] && has "$T/out" "^Usage: merge-when-green.sh " && [ ! -s "$STUB/gh.log" ]'
done
for moment in before during comment; do
  fresh "retarget-$moment"
  merge_fixture
  case $moment in
    before) answer "$D" 1 "$H false release" ;;
    during)
      answer "$W" 1 'in_progress -'
      answer "$D" 2 "$H false release" ;;
    comment) touch "$STUB/retarget-during-comment" ;;
  esac
  merge_now > "$T/out" 2>&1
  rc=$?
  check "retarget $moment the CI wait prevents merge" '[ $rc -eq 1 ] && has "$T/out" "not the default branch main" && ! has "$STUB/gh.log" "pr merge"'
  if [ "$moment" = comment ]; then
    check "retarget regression changes the base during the posted comment" 'has "$STUB/gh.log" "pr comment" && [ "$(cat "$STUB/$D.count")" -eq 2 ]'
  fi
done
fresh merge-trunk
merge_fixture
git update-ref refs/remotes/origin/trunk HEAD
git remote set-head origin trunk
answer "$D" 1 "$H false trunk"
merge_now > "$T/out" 2>&1
check "merge accepts the default branch from origin/HEAD when it is trunk" '[ $? -eq 0 ] && has "$STUB/gh.log" "pr merge"'
git remote set-head origin main
fresh green
merge_fixture
answer "$K" 1 "$H
CheckRun IN_PROGRESS - - tests"
answer "$K" 2 "$H
CheckRun COMPLETED SUCCESS - tests
CheckRun COMPLETED SKIPPED - reuse
StatusContext - - SUCCESS legacy"
answer "$W" 1 'in_progress -'
answer "$W" 2 'completed success'
sh "$S/merge-when-green.sh" --until 2099-12-31 o/r 9 "$H" --merge "Merged by the orchestrator on P's delegation of 2026-12-05." tests -- true > "$T/out"
check "merge waits, classifies raw checks, then merges pinned to the head" \
  '[ $? -eq 0 ] && [ "$(cat "$STUB/$K.count")" -eq 2 ] && has "$STUB/gh.log" "pr merge 9 --repo o/r --merge --match-head-commit $H --body Merged by the orchestrator" && has "$T/out" "merged #9 at abc123"'
check "merge records the prefixed delegation before requesting the merge" 'has "$STUB/gh.log" "pr comment 9 --repo o/r --body Merged by the orchestrator on P.s delegation of 2026-12-05. Merging under" && [ "$(sed -n "/pr comment/=" "$STUB/gh.log" | head -n 1)" -lt "$(sed -n "/pr merge/=" "$STUB/gh.log" | head -n 1)" ]'
for shared in same different unreadable; do
  fresh "open-head-$shared"
  merge_fixture
  case $shared in
    same) answer gh-pr-list-number,headRefOid 1 "9 $H
10 $H" ;;
    different) answer gh-pr-list-number,headRefOid 1 "9 $H
10 2222222222222222222222222222222222222222" ;;
    unreadable) answer gh-pr-list-number,headRefOid 1 '' 1 ;;
  esac
  merge_now > "$T/out" 2>&1
  rc=$?
  if [ "$shared" = different ]; then
    check "another open PR with a different head permits this merge" '[ $rc -eq 0 ] && has "$STUB/gh.log" "pr merge"'
  else
    check "merge refuses $shared open PR heads" '[ $rc -eq 1 ] && ! has "$STUB/gh.log" "pr merge" && ! has "$STUB/gh.log" "pr comment"'
  fi
done
for count in 999 1000; do
  fresh "open-head-limit-$count"
  merge_fixture
  awk -v n="$count" -v head="$H" 'BEGIN { print 9, head; for (i=1; i<n; i++) print i+10, "2222222222222222222222222222222222222222" }' > "$STUB/gh-pr-list-number,headRefOid.1"
  merge_now > "$T/out" 2>&1
  rc=$?
  if [ "$count" -eq 999 ]; then
    check "merge can verify 999 open PR heads" '[ $rc -eq 0 ] && has "$STUB/gh.log" "pr merge"'
  else
    check "merge refuses a truncated list of 1000 open PR heads" '[ $rc -eq 1 ] && has "$T/out" "too many open PRs" && ! has "$STUB/gh.log" "pr merge"'
  fi
done
fresh legacy-success
merge_fixture
answer "$K" 1 "$H
StatusContext - - SUCCESS legacy"
sh "$S/merge-when-green.sh" --until 2099-12-31 o/r 9 "$H" --merge prefix legacy -- true > "$T/out"
check "a successful StatusContext cannot replace a PR-event job" '[ $? -eq 1 ] && ! has "$STUB/gh.log" "pr merge"'
fresh moved
merge_fixture
answer "$K" 1 '2222222222222222222222222222222222222222'
merge_now > "$T/out"
check "merge refuses a moved head" '[ $? -eq 1 ] && ! has "$STUB/gh.log" "pr merge" && has "$T/out" "not the reviewed"'
for record in 'IN_PROGRESS SUCCESS' 'QUEUED -' 'COMPLETED FAILURE' 'COMPLETED CANCELLED' 'COMPLETED TIMED_OUT' 'COMPLETED ACTION_REQUIRED' 'COMPLETED -' 'BOGUS SUCCESS'; do
  fresh "check-$(echo "$record" | tr ' ' '-')"
  merge_fixture
  answer "$K" 1 "$H
CheckRun COMPLETED SUCCESS - lint
CheckRun $record - tests"
  merge_now > "$T/out"
  check "merge refuses raw CheckRun $record" '[ $? -eq 1 ] && ! has "$STUB/gh.log" "pr merge"'
done
for state in PENDING EXPECTED FAILURE ERROR UNKNOWN; do
  fresh "context-$state"
  merge_fixture
  answer "$K" 1 "$H
CheckRun COMPLETED SUCCESS - tests
StatusContext - - $state legacy"
  merge_now > "$T/out"
  check "merge refuses raw StatusContext $state" '[ $? -eq 1 ] && ! has "$STUB/gh.log" "pr merge"'
done
for record in 'in_progress success' 'queued -' 'completed failure' 'completed cancelled' 'completed timed_out' 'completed -' 'bogus success'; do
  fresh "run-$(echo "$record" | tr ' ' '-')"
  merge_fixture
  answer "$W" 1 "completed success
$record"
  merge_now > "$T/out"
  check "merge refuses raw workflow $record" '[ $? -eq 1 ] && ! has "$STUB/gh.log" "pr merge"'
done
for state in none skipped neutral; do
  fresh "no-success-$state"
  merge_fixture
  if [ "$state" = none ]; then answer "$K" 1 "$H"; else
    answer "$K" 1 "$H
CheckRun COMPLETED $(echo "$state" | tr 'a-z' 'A-Z') - tests"
  fi
  merge_now > "$T/out"
  check "merge waits then refuses $state checks" '[ $? -eq 1 ] && ! has "$STUB/gh.log" "pr merge" && [ "$(cat "$STUB/$K.count")" -eq 3 ]'
  fresh "no-run-success-$state"
  merge_fixture
  if [ "$state" = none ]; then answer "$W" 1 ''; else answer "$W" 1 "completed $state"; fi
  merge_now > "$T/out"
  check "merge waits then refuses $state workflows" '[ $? -eq 1 ] && ! has "$STUB/gh.log" "pr merge" && [ "$(cat "$STUB/$W.count")" -eq 3 ]'
done
fresh ready-run-starts-late
merge_fixture
answer "$K" 1 "$H
CheckRun COMPLETED SKIPPED - draft"
answer "$K" 2 "$H
CheckRun COMPLETED SUCCESS - ready"
answer "$W" 1 'completed skipped'
answer "$W" 2 'completed success'
sh "$S/merge-when-green.sh" --until 2099-12-31 o/r 9 "$H" --merge prefix ready -- true > "$T/out"
check "merge waits through draft-only skipped CI" '[ $? -eq 0 ] && [ "$(cat "$STUB/$K.count")" -eq 2 ]'
for verdict in SUCCESS FAILURE; do
  fresh "late-gate-$verdict"
  merge_fixture
  answer "$W" 1 'in_progress -'
  answer "$K" 2 "$H
CheckRun COMPLETED SUCCESS - tests
CheckRun COMPLETED $verdict - quality"
  answer "$W" 2 "completed $(echo "$verdict" | tr 'A-Z' 'a-z')"
  merge_now > "$T/out"
  rc=$?
  if [ "$verdict" = SUCCESS ]; then
    check "merge waits for a gate created after tests, then passes" '[ $rc -eq 0 ] && [ "$(cat "$STUB/$K.count")" -eq 2 ]'
  else
    check "merge waits for a gate created after tests, then refuses" '[ $rc -eq 1 ] && ! has "$STUB/gh.log" "pr merge" && has "$T/out" quality'
  fi
done
for reply in 'OPEN -' 'MERGED -'; do
  fresh "queued-$(echo "$reply" | tr ' ' '-')"
  merge_fixture
  answer gh-pr-view-state,mergeCommit 1 "$reply"
  merge_now > "$T/out"
  check "merge reports requested but unconfirmed for $reply, with its delegation already recorded" '[ $? -eq 1 ] && has "$T/out" "requested, not confirmed" && has "$STUB/gh.log" "pr comment.*prefix Merging under" && ! has "$T/out" "^merged #"'
done

# Every configured name must arrive, even while other events are green.
for late in tests quality 'policy gate'; do
  for verdict in SUCCESS FAILURE; do
    fresh "required-late-$(echo "$late-$verdict" | tr ' ' '-')"
    merge_fixture
    {
      echo "$H"
      for name in tests quality 'policy gate'; do
        [ "$name" = "$late" ] || echo "CheckRun COMPLETED SUCCESS - $name"
      done
    } > "$STUB/$K.1"
    {
      echo "$H"
      for name in tests quality 'policy gate'; do
        if [ "$name" = "$late" ]; then result=$verdict; else result=SUCCESS; fi
        echo "CheckRun COMPLETED $result - $name"
      done
    } > "$STUB/$K.2"
    sed '1d' "$STUB/$K.1" > "$STUB/gh-api---paginate.1"
    sed '1d' "$STUB/$K.2" > "$STUB/gh-api---paginate.2"
    sh "$S/merge-when-green.sh" --until 2099-12-31 o/r 9 "$H" --merge prefix tests quality 'policy gate' -- true > "$T/out"
    rc=$?
    if [ "$verdict" = SUCCESS ]; then
      check "merge waits for required $late" '[ $rc -eq 0 ] && [ "$(cat "$STUB/$K.count")" -eq 2 ]'
    else
      check "merge refuses late failed $late" '[ $rc -eq 1 ] && ! has "$STUB/gh.log" "pr merge" && [ "$(cat "$STUB/$K.count")" -eq 2 ]'
    fi
  done
done
for moment in before during after; do
  fresh "draft-$moment"
  merge_fixture
  case $moment in
    before) answer "$D" 1 "$H true main" ;;
    during)
      answer "$W" 1 'in_progress -'
      answer "$W" 2 'completed success'
      answer "$D" 2 "$H true main" ;;
    after) answer "$D" 2 "$H true main" ;;
  esac
  merge_now > "$T/out"
  check "draft placed $moment the CI wait stops merge" '[ $? -eq 1 ] && ! has "$STUB/gh.log" "pr merge" && has "$T/out" draft'
done
for count in 999 1000; do
  fresh "merge-run-limit-$count"
  merge_fixture
  awk -v n="$count" 'BEGIN { print "completed success pull_request 42"; for (i=1; i<n; i++) print "completed success push 41" }' > "$STUB/$W.1"
  merge_now > "$T/out"
  rc=$?
  if [ "$count" -eq 999 ]; then
    check "merge can verify 999 runs" '[ $rc -eq 0 ] && has "$STUB/gh.log" "pr merge"'
  else
    check "merge refuses the 1000-run truncation boundary" '[ $rc -eq 1 ] && has "$T/out" "too many CI runs" && ! has "$STUB/gh.log" "pr merge"'
  fi
done
fresh refused
merge_fixture
answer gh-pr-merge 1 '' 1
merge_now > "$T/out"
check "merge reports a refused merge, with its delegation recorded" '[ $? -eq 1 ] && has "$STUB/gh.log" "--merge --match-head-commit $H --body prefix" && has "$STUB/gh.log" "pr comment"'
for method in --rebase --squash; do
  fresh "method-$method"
  sh "$S/merge-when-green.sh" --until 2099-12-31 o/r 9 "$H" "$method" prefix tests -- true > "$T/out" 2>&1
  check "delegated merges refuse $method" '[ $? -eq 2 ] && [ ! -s "$STUB/gh.log" ]'
done
fresh delegation-comment-failed
merge_fixture
answer gh-pr-comment 1 '' 1
merge_now > "$T/out" 2>&1
check "a failed delegation comment stops the merge request" '[ $? -eq 1 ] && ! has "$STUB/gh.log" "pr merge" && has "$T/out" "delegation comment"'
for unread in "$K" "$W"; do
  fresh "unread-$unread"
  merge_fixture
  answer "$unread" 1 '' 1
  merge_now > "$T/out"
  check "merge stops when $unread cannot be read" '[ $? -eq 1 ] && ! has "$STUB/gh.log" "pr merge"'
done

### Merge preconditions, including a hold placed during the CI wait.
for event in push workflow_dispatch; do
  fresh "same-name-$event"
  merge_fixture
  printf 'completed success %s 41\n' "$event" > "$STUB/$W.1"
  printf 'completed success %s 41\nin_progress - pull_request 42\n' "$event" > "$STUB/$W.2"
  printf 'completed success %s 41\ncompleted failure pull_request 42\n' "$event" > "$STUB/$W.3"
  answer gh-api---paginate-41 1 'CheckRun COMPLETED SUCCESS - tests'
  answer gh-api---paginate-42 1 'CheckRun IN_PROGRESS - - tests'
  answer gh-api---paginate-42 2 'CheckRun COMPLETED FAILURE - tests'
  merge_now > "$T/out" 2>&1
  check "same-name $event success waits for the late PR run and refuses its failure" '[ $? -eq 1 ] && [ "$(cat "$STUB/$W.count")" -eq 3 ] && [ "$(cat "$STUB/gh-api---paginate-42.count")" -eq 2 ] && ! has "$STUB/gh.log" "pr merge" && has "$T/out" "tests"'
done
fresh delegation-expires
merge_fixture
answer "$W" 1 'in_progress -'
answer "$W" 2 'completed success'
cat > "$T/bin/date" <<'EOF'
#!/bin/sh
n=$(($(cat "$STUB/date.count" 2>/dev/null || echo 0) + 1))
echo "$n" > "$STUB/date.count"
if [ "$n" -eq 1 ]; then echo 2099-12-31; else echo 2100-01-01; fi
EOF
chmod +x "$T/bin/date"
merge_now > "$T/out" 2>&1
check "delegation expiring during the wait prevents merge and precondition" '[ $? -eq 1 ] && [ "$(cat "$STUB/$W.count")" -eq 2 ] && ! has "$STUB/gh.log" "pr merge" && has "$T/out" "delegation expired"'
rm "$T/bin/date"
for moment in comment precondition; do
  fresh "expiry-during-$moment"
  merge_fixture
  echo 2099-12-31 > "$STUB/today"
  touch "$STUB/expire-during-$moment"
  cat > "$T/bin/date" <<'EOF'
#!/bin/sh
cat "$STUB/today"
EOF
  chmod +x "$T/bin/date"
  sh "$S/merge-when-green.sh" --until 2099-12-31 o/r 9 "$H" --merge prefix tests -- sh -c '
    echo ran > "$STUB/precondition-ran"
    [ ! -e "$STUB/expire-during-precondition" ] || echo 2100-01-01 > "$STUB/today"
  ' > "$T/out" 2>&1
  check "expiry during the $moment is caught by the final date check" '[ $? -eq 1 ] && has "$STUB/gh.log" "pr comment" && [ -f "$STUB/precondition-ran" ] && ! has "$STUB/gh.log" "pr merge" && has "$T/out" "delegation expired"'
  rm "$T/bin/date"
done

fid_ready_fixture() {
  answer fid-show-TASK-1 1 "$(cat "$here/tests/fixtures/orchestrate/fid-show.json")"
  answer fid-status 1 '{"result":{"needs_you":[{"kind":"merge","subject":{"id":"TASK-1"}}]}}'
  answer fid-sql 1 '[{"verdict":"MERGE"}]'
}
for lane in standard routine assured missing unknown; do
  fresh "lane-$lane"
  fid_ready_fixture
  python3 -I - "$STUB/fid-show-TASK-1.1" "$lane" <<'PY'
import json, pathlib, sys
p = pathlib.Path(sys.argv[1])
data = json.loads(p.read_text())
issue = data["result"]["issue"]
if sys.argv[2] == "missing":
    del issue["lane"]
else:
    issue["lane"] = sys.argv[2]
p.write_text(json.dumps(data))
PY
  ORCH_MERGE_REPO=o/r ORCH_MERGE_PR=9 ORCH_MERGE_HEAD=$H sh "$S/fid-merge-ready.sh" TASK-1 HOF-1 > "$T/out" 2>&1
  rc=$?
  case $lane in
    standard | routine) check "$lane task passes the merge gate" '[ $rc -eq 0 ]' ;;
    *) check "$lane lane refuses the merge gate" '[ $rc -eq 1 ] && has "$T/out" "lane is outside" && ! has "$STUB/fid.log" sql' ;;
  esac
done
for mismatch in repo pr head; do
  fresh "handoff-$mismatch"
  fid_ready_fixture
  repo=o/r pr=9 head=$H
  case $mismatch in repo) repo=o/other ;; pr) pr=12 ;; head) head=2222222222222222222222222222222222222222 ;; esac
  ORCH_MERGE_REPO=$repo ORCH_MERGE_PR=$pr ORCH_MERGE_HEAD=$head sh "$S/fid-merge-ready.sh" TASK-1 HOF-1 > "$T/out" 2>&1
  check "hand-off with mismatched $mismatch refuses" '[ $? -eq 1 ] && has "$T/out" "does not match" && ! has "$STUB/fid.log" sql'
done
fresh precondition-missing-identity
fid_ready_fixture
sh "$S/fid-merge-ready.sh" TASK-1 HOF-1 > "$T/out" 2>&1
check "fid gate refuses without the merge script's identity" '[ $? -eq 1 ] && has "$T/out" "missing merge identity" && [ ! -s "$STUB/fid.log" ]'
fresh precondition-wrong-pr
merge_fixture
fid_ready_fixture
python3 -I - "$STUB/fid-show-TASK-1.1" <<'PY'
import json, pathlib, sys
p = pathlib.Path(sys.argv[1])
data = json.loads(p.read_text())
data["result"]["handoff"].update(pr="https://github.com/o/r/pull/12", head="2" * 40)
p.write_text(json.dumps(data))
PY
ORCH_MERGE_REPO=o/r ORCH_MERGE_PR=12 ORCH_MERGE_HEAD=2222222222222222222222222222222222222222 \
  sh "$S/merge-when-green.sh" --until 2099-12-31 o/r 9 "$H" --merge prefix tests -- sh "$S/fid-merge-ready.sh" TASK-1 HOF-1 > "$T/out" 2>&1
check "merge overrides a mismatched precondition identity and refuses another PR's hand-off" '[ $? -eq 1 ] && has "$T/out" "does not match" && ! has "$STUB/gh.log" "pr merge" && ! has "$STUB/fid.log" sql'
fresh precondition-current
merge_fixture
fid_ready_fixture
sh "$S/merge-when-green.sh" --until 2099-12-31 o/r 9 "$H" --merge prefix tests -- sh "$S/fid-merge-ready.sh" TASK-1 HOF-1 > "$T/out"
check "merge runs the fid precondition before merging" '[ $? -eq 0 ] && has "$STUB/fid.log" "show TASK-1 --json" && has "$STUB/fid.log" "status --json" && has "$STUB/fid.log" "handoff_id = .HOF-1." && has "$STUB/gh.log" "pr merge"'
fresh hold-during-wait
merge_fixture
fid_ready_fixture
answer "$W" 1 'in_progress -'
answer "$W" 2 'completed success'
echo '{"result":{"needs_you":[{"kind":"held","subject":{"id":"TASK-1"}}]}}' > "$STUB/hold-during-wait"
sh "$S/merge-when-green.sh" --until 2099-12-31 o/r 9 "$H" --merge prefix tests -- sh "$S/fid-merge-ready.sh" TASK-1 HOF-1 > "$T/out" 2>&1
check "a hold placed during the wait refuses the merge" '[ $? -eq 1 ] && [ "$(cat "$STUB/$W.count")" -eq 2 ] && ! has "$STUB/gh.log" "pr merge" && has "$T/out" "merge hold"'
fresh hold-during-comment
merge_fixture
fid_ready_fixture
echo '{"result":{"needs_you":[{"kind":"held","subject":{"id":"TASK-1"}}]}}' > "$STUB/hold-during-comment"
sh "$S/merge-when-green.sh" --until 2099-12-31 o/r 9 "$H" --merge prefix tests -- sh "$S/fid-merge-ready.sh" TASK-1 HOF-1 > "$T/out" 2>&1
check "a hold placed during the delegation comment refuses the merge" '[ $? -eq 1 ] && has "$STUB/gh.log" "pr comment" && has "$STUB/fid.log" "status --json" && ! has "$STUB/gh.log" "pr merge" && has "$T/out" "merge hold"'
fresh final-merge-order
merge_fixture
sh "$S/merge-when-green.sh" --until 2099-12-31 o/r 9 "$H" --merge prefix tests -- sh -c 'echo precondition >> "$STUB/gh.log"' > "$T/out" 2>&1
rc=$?
awk '/^pr comment / { last=1; next } last { print; if (/^pr merge /) exit }' "$STUB/gh.log" > "$T/final-order"
check "only the precondition and head/draft/base read follow the comment before the pinned merge" '[ $rc -eq 0 ] && [ "$(wc -l < "$T/final-order")" -eq 3 ] && [ "$(head -n 1 "$T/final-order")" = precondition ] && sed -n 2p "$T/final-order" | grep -q "headRefOid,isDraft,baseRefName" && tail -n 1 "$T/final-order" | grep -q "^pr merge "'
for problem in handoff unlisted judge; do
  fresh "precondition-$problem"
  merge_fixture
  fid_ready_fixture
  case $problem in
    handoff) sed s/HOF-1/HOF-new/ "$here/tests/fixtures/orchestrate/fid-show.json" > "$STUB/fid-show-TASK-1.1" ;;
    unlisted) answer fid-status 1 '{"result":{"needs_you":[{"kind":"merge","subject":{"id":"TASK-other"}}]}}' ;;
    judge) answer fid-sql 1 '[{"verdict":"HOLD"}]' ;;
  esac
  sh "$S/merge-when-green.sh" --until 2099-12-31 o/r 9 "$H" --merge prefix tests -- sh "$S/fid-merge-ready.sh" TASK-1 HOF-1 > "$T/out" 2>&1
  check "merge precondition refuses $problem" '[ $? -eq 1 ] && ! has "$STUB/gh.log" "pr merge"'
done

### after-merge.sh
cd "$T" || exit 1
P=gh-pr-view-state,mergeCommit,mergedAt,baseRefName
R=gh-run-list-status,conclusion,event,databaseId,headBranch
J=gh-api---paginate
project am
project am-missing-default
M_missing=$(upstream am-missing-default docs.md missing-default)
was_missing=$(git -C "$T/am-missing-default" rev-parse HEAD)
fresh watcher-missing-default
answer "$P" 1 "MERGED $M_missing 2026-12-14T10:00:05Z main"
answer "$R" 1 'completed success ci'
git -C "$T/am-missing-default" symbolic-ref --delete refs/remotes/origin/HEAD
(cd "$T/am-missing-default" && sh "$S/after-merge.sh" --loop .orchestration/wt E-1 o/r 5 quality) > "$T/out" 2>&1
check "after-merge refuses unreadable origin/HEAD before GitHub, ff or restart" '[ $? -eq 1 ] && has "$T/out" "couldn.t read the default branch" && [ ! -s "$STUB/gh.log" ] && ! has "$T/out" fast-forwarded && [ "$(git -C "$T/am-missing-default" rev-parse HEAD)" = "$was_missing" ] && [ ! -d "$T/am-missing-default/.orchestration/wt" ]'

for moment in wait fetch; do
  project "am-default-$moment"
  checkout=$T/am-default-$moment
  M_default=$(upstream "am-default-$moment" docs.md changed-default)
  was_default=$(git -C "$checkout" rev-parse HEAD)
  git -C "$checkout" update-ref refs/remotes/origin/trunk HEAD
  fresh "watcher-default-changed-$moment"
  answer "$P" 1 "MERGED $M_default 2026-12-14T10:00:05Z main"
  answer "$R" 1 'completed success ci'
  if [ "$moment" = wait ]; then
    answer "$P" 1 'OPEN - - main'
    answer "$P" 2 "MERGED $M_default 2026-12-14T10:00:05Z main"
    touch "$STUB/change-default-$P.2"
  else
    REAL_GIT=$(command -v git)
    WATCH_CHECKOUT=$checkout
    export REAL_GIT WATCH_CHECKOUT
    cat > "$T/bin/git" <<'EOF'
#!/bin/sh
"$REAL_GIT" "$@" || exit $?
case " $* " in *' fetch -q origin '*)
  "$REAL_GIT" -C "$WATCH_CHECKOUT" symbolic-ref refs/remotes/origin/HEAD refs/remotes/origin/trunk || exit 99
  touch "$STUB/default-changed-after-fetch" ;;
esac
EOF
    chmod +x "$T/bin/git"
  fi
  (cd "$checkout" && sh "$S/after-merge.sh" --loop .orchestration/wt E-1 o/r 5 quality) > "$T/out" 2>&1
  rc=$?
  check "after-merge refuses a default branch changed during $moment" '[ $rc -eq 1 ] && has "$T/out" "default branch changed" && ! has "$T/out" fast-forwarded && [ "$(git -C "$checkout" rev-parse HEAD)" = "$was_default" ] && [ ! -d "$checkout/.orchestration/wt" ]'
  if [ "$moment" = wait ]; then
    check "watcher default-change regression reaches its second PR read" '[ "$(cat "$STUB/$P.count")" -eq 2 ] && [ ! -e "$STUB/$R.count" ]'
  else
    check "watcher default-change regression changes origin/HEAD after fetch" '[ -f "$STUB/default-changed-after-fetch" ] && has "$T/out" "CI passed"'
    rm "$T/bin/git"
  fi
done

for malformed in empty spaces newline multiline trailing-newline; do
  fresh "watcher-check-$malformed"
  case $malformed in
    empty) name='' ;;
    spaces) name=' 	 ' ;;
    newline) name='
' ;;
    multiline) name='missing
quality' ;;
    trailing-newline) name='quality
' ;;
  esac
  (cd "$T/am" && sh "$S/after-merge.sh" --loop .orchestration/wt E-1 o/r 5 "$name") > "$T/out" 2>&1
  check "after-merge refuses a $malformed check argument before GitHub or restart" '[ $? -eq 2 ] && has "$T/out" "^Usage: after-merge.sh " && [ ! -s "$STUB/gh.log" ] && [ ! -d "$T/am/.orchestration/wt" ]'
done
for empty in fid worktree epic; do
  fresh "empty-watcher-$empty"
  (
    case $empty in
      fid) set -- --fid '' ;;
      worktree) set -- --loop '' E-1 ;;
      epic) set -- --loop .orchestration/wt '' ;;
    esac
    cd "$T/am" && sh "$S/after-merge.sh" "$@" o/r 5 quality
  ) > "$T/out" 2>&1
  check "after-merge refuses an empty $empty argument before reading a PR" '[ $? -eq 2 ] && [ ! -s "$STUB/gh.log" ] && [ ! -d "$T/am/.orchestration/wt" ]'
done
fresh closed
answer "$P" 1 'CLOSED - - main'
(cd "$T/am" && sh "$S/after-merge.sh" o/r 5 quality) > "$T/out"
check "after-merge stops on a PR closed unmerged" '[ $? -eq 1 ] && has "$T/out" "closed without merging"'
M=$(upstream am docs.md text)
for moment in open merged; do
  project "am-release-$moment"
  checkout=$T/am-release-$moment
  git -C "$checkout" checkout -qb release
  git -C "$checkout" push -q origin release
  was=$(git -C "$checkout" rev-parse HEAD)
  fresh "watcher-release-$moment"
  answer "$P" 1 "OPEN - - release"
  if [ "$moment" = merged ]; then
    answer "$P" 1 "MERGED $was 2026-12-14T10:00:05Z release"
    printf 'completed success push 41 release\n' > "$STUB/$R.1"
  fi
  (cd "$checkout" && sh "$S/after-merge.sh" --loop .orchestration/wt E-1 o/r 5 quality) > "$T/out" 2>&1
  check "after-merge refuses a $moment PR targeting release before accepting push CI" '[ $? -eq 1 ] && has "$T/out" "not the default branch main" && [ ! -e "$STUB/$R.count" ] && [ "$(git -C "$checkout" rev-parse HEAD)" = "$was" ] && [ ! -d "$checkout/.orchestration/wt" ]'
done
project am-trunk
checkout=$T/am-trunk
M_trunk=$(upstream am-trunk docs.md trunk-merge)
git -C "$checkout-up" push -q origin main:trunk
git -C "$checkout" fetch -q origin
git -C "$checkout" branch -m main trunk
git -C "$checkout" remote set-head origin trunk
fresh watcher-trunk
answer "$P" 1 "MERGED $M_trunk 2026-12-14T10:00:05Z trunk"
printf 'completed success push 41 trunk\n' > "$STUB/$R.1"
(cd "$checkout" && sh "$S/after-merge.sh" o/r 5 quality) > "$T/out" 2>&1
check "after-merge accepts push CI and fast-forwards on the default branch trunk" '[ $? -eq 0 ] && [ "$(git -C "$checkout" rev-parse HEAD)" = "$M_trunk" ] && has "$T/out" fast-forwarded'
fresh merged
answer "$P" 1 'OPEN - - main'
answer "$P" 2 "MERGED $M 2026-12-14T10:00:05Z main"
answer "$R" 1 ''
answer "$R" 2 'in_progress - ci'
answer "$R" 3 'completed success ci
completed skipped docs'
answer fid-show-TASK-current 1 '{"result":{"issue":{"id":"TASK-current","parent_id":"E-current"},"handoff":{"pr":"https://github.com/o/r/pull/5","head":"1111111111111111111111111111111111111111"},"approval":{"state":"current","at":"2026-12-14T10:00:01Z"}}}'
(cd "$T/am" && sh "$S/after-merge.sh" --fid TASK-current o/r 5 quality) > "$T/out"
check "after-merge waits for merge and every CI run, then fast-forwards" '[ $? -eq 0 ] && [ "$(git -C "$T/am" rev-parse HEAD)" = "$M" ] && has "$T/out" "CI passed" && has "$STUB/gh.log" "--commit $M"'
check "after-merge reads the current task approval" 'has "$T/out" "came before the merge" && has "$STUB/fid.log" "show TASK-current --json" && ! has "$STUB/fid.log" sql'
for parent in wrong missing; do
  fresh "watcher-parent-$parent"
  answer "$P" 1 "MERGED $M 2026-12-14T10:00:05Z main"
  answer "$R" 1 'completed success ci'
  if [ "$parent" = wrong ]; then field=',"parent_id":"E-other"'; else field=; fi
  answer fid-show-TASK-current 1 "{\"result\":{\"issue\":{\"id\":\"TASK-current\"$field},\"handoff\":{\"pr\":\"https://github.com/o/r/pull/5\",\"head\":\"$H\"},\"approval\":{\"state\":\"current\",\"at\":\"2026-12-14T10:00:01Z\"}}}"
  (cd "$T/am" && sh "$S/after-merge.sh" --fid TASK-current --loop .orchestration/wt E-current o/r 5 quality) > "$T/out" 2>&1
  check "after-merge refuses a $parent task parent before restarting the epic" '[ $? -eq 1 ] && has "$T/out" "parent does not match" && ! has "$T/out" "came before" && [ ! -d "$T/am/.orchestration/wt" ]'
done
for late in quality 'policy gate'; do
  fresh "push-check-late-$(echo "$late" | tr ' ' '-')"
  answer "$P" 1 "MERGED $M 2026-12-14T10:00:05Z main"
  answer "$R" 1 'completed success ci'
  if [ "$late" = quality ]; then early='policy gate'; else early=quality; fi
  answer "$J" 1 "CheckRun COMPLETED SUCCESS - $early"
  answer "$J" 2 'CheckRun COMPLETED SUCCESS - quality
CheckRun COMPLETED SUCCESS - policy gate'
  (cd "$T/am" && sh "$S/after-merge.sh" o/r 5 quality 'policy gate') > "$T/out"
  check "after-merge waits for required push check $late" '[ $? -eq 0 ] && [ "$(cat "$STUB/$J.count")" -eq 2 ]'
done
for event in workflow_dispatch pull_request; do
  fresh "wrong-event-$event"
  answer "$P" 1 "MERGED $M 2026-12-14T10:00:05Z main"
  answer "$R" 1 'completed success ci'
  printf 'completed success %s 41 main\n' "$event" > "$STUB/$R.1"
  (cd "$T/am" && sh "$S/after-merge.sh" o/r 5 quality) > "$T/out"
  check "$event alone cannot satisfy default-branch push checks" '[ $? -eq 1 ] && has "$T/out" "no successful CI runs yet" && [ "$(cat "$STUB/$R.count")" -eq 3 ] && ! has "$T/out" fast-forwarded && [ ! -e "$STUB/$J.count" ]'
done
fresh wrong-push-branch
answer "$P" 1 "MERGED $M 2026-12-14T10:00:05Z main"
printf 'completed success push 41 topic\n' > "$STUB/$R.1"
(cd "$T/am" && sh "$S/after-merge.sh" o/r 5 quality) > "$T/out"
check "push checks from another branch cannot restart the loop" '[ $? -eq 1 ] && ! has "$T/out" fast-forwarded && [ ! -e "$STUB/$J.count" ]'
for count in 999 1000; do
  fresh "after-run-limit-$count"
  answer "$P" 1 "MERGED $M 2026-12-14T10:00:05Z main"
  awk -v n="$count" 'BEGIN { print "completed success push 41 main"; for (i=1; i<n; i++) print "completed success workflow_dispatch 42 main" }' > "$STUB/$R.1"
  (cd "$T/am" && sh "$S/after-merge.sh" o/r 5 quality) > "$T/out"
  rc=$?
  if [ "$count" -eq 999 ]; then
    check "after-merge can verify 999 runs" '[ $rc -eq 0 ]'
  else
    check "after-merge refuses the 1000-run truncation boundary" '[ $rc -eq 1 ] && has "$T/out" "too many CI runs" && ! has "$T/out" fast-forwarded'
  fi
done
for currency in stale missing current; do
  fresh "approval-$currency"
  answer "$P" 1 "MERGED $M 2026-12-14T10:00:05Z main"
  answer "$R" 1 'completed success ci'
  answer "fid-show-TASK-$currency" 1 "{\"result\":{\"issue\":{\"id\":\"TASK-$currency\",\"parent_id\":\"E-$currency\"},\"handoff\":{\"pr\":\"https://github.com/o/r/pull/5\",\"head\":\"$H\"},\"approval\":{\"state\":\"$currency\",\"at\":\"2026-12-14T10:00:01Z\"}}}"
  (cd "$T/am" && sh "$S/after-merge.sh" --fid "TASK-$currency" o/r 5 quality) > "$T/out"
  rc=$?
  if [ "$currency" = current ]; then
    check "current approval on its own epic counts" '[ $rc -eq 0 ] && has "$T/out" "came before"'
  else
    check "$currency approval on its own epic does not count" '[ $rc -eq 0 ] && has "$T/out" "NO CURRENT APPROVAL" && ! has "$T/out" "came before"'
  fi
done
fresh late
answer "$P" 1 "MERGED $M 2026-12-14T10:00:05Z main"
answer "$R" 1 'completed success ci'
answer fid-show-TASK-late 1 '{"result":{"issue":{"id":"TASK-late"},"handoff":{"pr":"https://github.com/o/r/pull/5","head":"1111111111111111111111111111111111111111"},"approval":{"state":"current","at":"2026-12-14T10:00:07Z"}}}'
(cd "$T/am" && sh "$S/after-merge.sh" --fid TASK-late o/r 5 quality) > "$T/out"
check "after-merge flags a current approval recorded after the merge" '[ $? -eq 0 ] && has "$T/out" "APPROVAL AFTER MERGE"'
for mismatch in pr head task; do
  fresh "approval-wrong-$mismatch"
  answer "$P" 1 "MERGED $M 2026-12-14T10:00:05Z main"
  answer "$R" 1 'completed success ci'
  python3 -I - "$here/tests/fixtures/orchestrate/fid-show.json" "$STUB/fid-show-TASK-1.1" "$mismatch" <<'PY'
import json, pathlib, sys
source, target, mismatch = sys.argv[1:]
data = json.loads(pathlib.Path(source).read_text())
data["result"]["handoff"]["pr"] = "https://github.com/o/r/pull/5"
if mismatch == "pr":
    data["result"]["handoff"]["pr"] = "https://github.com/o/r/pull/12"
elif mismatch == "head":
    data["result"]["handoff"]["head"] = "2" * 40
else:
    data["result"]["issue"]["id"] = "TASK-other"
pathlib.Path(target).write_text(json.dumps(data))
PY
  (cd "$T/am" && sh "$S/after-merge.sh" --fid TASK-1 o/r 5 quality) > "$T/out" 2>&1
  check "after-merge refuses an approval for a mismatched $mismatch" '[ $? -eq 1 ] && ! has "$T/out" "came before" && ! has "$T/out" fast-forwarded'
done
M=$(upstream am docs.md next)
was=$(git -C "$T/am" rev-parse HEAD)
for record in '' 'completed skipped ci' 'completed neutral ci' 'in_progress success ci' 'completed failure ci' 'completed cancelled ci' 'completed timed_out ci' 'completed - ci'; do
  fresh "after-ci-$(echo "$record" | tr ' ' '-')"
  answer "$P" 1 "MERGED $M 2026-12-14T12:00:00Z main"
  answer "$R" 1 "$record"
  (cd "$T/am" && sh "$S/after-merge.sh" --loop .orchestration/wt E-1 o/r 7 quality) > "$T/out"
  check "after-merge refuses raw CI [$record] before ff or restart" '[ $? -eq 1 ] && [ "$(git -C "$T/am" rev-parse HEAD)" = "$was" ] && [ ! -d "$T/am/.orchestration/wt" ]'
done
fresh skipped-then-success
answer "$P" 1 "MERGED $M 2026-12-14T12:00:00Z main"
answer "$R" 1 'completed skipped ci'
answer "$R" 2 'completed success ci'
(cd "$T/am" && sh "$S/after-merge.sh" o/r 7 quality) > "$T/out"
check "after-merge waits through skipped-only runs" '[ $? -eq 0 ] && [ "$(cat "$STUB/$R.count")" -eq 2 ] && [ "$(git -C "$T/am" rev-parse HEAD)" = "$M" ]'
# Each refusal owns its checkout, including any accidental ff or loop restart.
for problem in dirty hidden-untracked late-hidden-untracked branch diverged status-failed status-after-ff-failed moved; do
  project "checkout-$problem"
  checkout=$T/checkout-$problem
  merge=$(upstream "checkout-$problem" docs.md checkout-guards)
  fresh "checkout-$problem"
  answer "$P" 1 "MERGED $merge 2026-12-14T12:00:00Z main"
  answer "$R" 1 'completed success ci'
  case $problem in
    dirty) echo local > "$checkout/untracked" ;;
    hidden-untracked)
      git -C "$checkout" config status.showUntrackedFiles no
      echo local > "$checkout/untracked" ;;
    late-hidden-untracked)
      git -C "$checkout" config status.showUntrackedFiles no
      REAL_GIT=$(command -v git)
      export REAL_GIT
      cat > "$T/bin/git" <<'EOF'
#!/bin/sh
"$REAL_GIT" "$@" || exit $?
case " $* " in *' merge -q --ff-only '*) echo late > untracked ;; esac
EOF
      chmod +x "$T/bin/git" ;;
    branch) git -C "$checkout" checkout -qb other ;;
    diverged) echo local > "$checkout/local"; git -C "$checkout" add local; git -C "$checkout" commit -qm local ;;
    moved) newer=$(upstream "checkout-$problem" docs.md moved-on) ;;
    status-*)
      REAL_GIT=$(command -v git)
      export REAL_GIT
      case $problem in status-failed) FAIL_STATUS_AT=1 ;; *) FAIL_STATUS_AT=2 ;; esac
      export FAIL_STATUS_AT
      cat > "$T/bin/git" <<'EOF'
#!/bin/sh
case " $* " in
  *' status --porcelain '*)
    n=$(($(cat "$STUB/status.count" 2>/dev/null || echo 0) + 1))
    echo "$n" > "$STUB/status.count"
    [ "$n" -ne "$FAIL_STATUS_AT" ] || exit 1 ;;
esac
exec "$REAL_GIT" "$@"
EOF
      chmod +x "$T/bin/git" ;;
  esac
  before=$(git -C "$checkout" rev-parse HEAD)
  (cd "$checkout" && sh "$S/after-merge.sh" --loop .orchestration/wt E-1 o/r 7 quality) > "$T/out" 2>&1
  rc=$?
  if [ "$problem" = late-hidden-untracked ]; then
    check "an untracked file appearing after ff stops restart despite git config" '[ $rc -eq 1 ] && has "$T/out" "checkout changed after" && [ -f "$checkout/untracked" ] && [ ! -d "$checkout/.orchestration/wt" ]'
  elif [ "$problem" = status-after-ff-failed ]; then
    check "failed status after ff stops restart" '[ $rc -eq 1 ] && has "$T/out" "couldn.t read checkout status" && [ ! -d "$checkout/.orchestration/wt" ]'
  else
    check "after-merge stops without restart when checkout is $problem" '[ $rc -eq 1 ] && [ "$(git -C "$checkout" rev-parse HEAD)" = "$before" ] && [ ! -d "$checkout/.orchestration/wt" ]'
  fi
  case $problem in
    dirty) rm "$checkout/untracked" ;;
    hidden-untracked | late-hidden-untracked)
      rm "$checkout/untracked"
      git -C "$checkout" config --unset status.showUntrackedFiles
      [ "$problem" != late-hidden-untracked ] || rm "$T/bin/git" ;;
    branch) git -C "$checkout" checkout -q main ;;
    status-*) rm "$T/bin/git" ;;
  esac
done
fresh loopchange
was=$(git -C "$T/am" rev-parse HEAD)
M=$(upstream am loops/loop.py 'import os; print("new loop", os.environ["LOOP_GH_REPO"])')
answer "$P" 1 "MERGED $M 2026-12-14T13:00:00Z main"
answer "$R" 1 'completed success ci'
(cd "$T/am" && sh "$S/after-merge.sh" --loop .orchestration/wt E-1 o/r 8 quality) > "$T/out"
check "after-merge stops before ff when loops changed" '[ $? -eq 1 ] && has "$T/out" "changed loops/" && [ "$(git -C "$T/am" rev-parse HEAD)" = "$was" ] && [ ! -d "$T/am/.orchestration/wt" ]'
check "the manual fast-forward command protects ignored files" 'has "$T/out" "git merge --ff-only --no-overwrite-ignore origin/main"'
git -C "$T/am" merge -q --ff-only origin/main
(cd "$T/am" && sh "$S/after-merge.sh" --loop .orchestration/wt E-1 o/r 8 quality) > "$T/out"
check "resumed watcher refuses a merged loop change after checkout already advanced" '[ $? -eq 1 ] && has "$T/out" "changed loops/" && [ "$(git -C "$T/am" rev-parse HEAD)" = "$M" ] && [ ! -d "$T/am/.orchestration/wt" ]'
fresh restart
M=$(upstream am docs.md restart)
answer "$P" 1 "MERGED $M 2026-12-14T14:00:00Z main"
answer "$R" 1 'completed success ci'
answer fid-show-TASK-current 1 "{\"result\":{\"issue\":{\"id\":\"TASK-current\",\"parent_id\":\"E-1\"},\"handoff\":{\"pr\":\"https://github.com/o/r/pull/9\",\"head\":\"$H\"},\"approval\":{\"state\":\"current\",\"at\":\"2026-12-14T10:00:01Z\"}}}"
(cd "$T/am" && LOOP_GH_REPO=o/other sh "$S/after-merge.sh" --fid TASK-current --loop .orchestration/wt E-1 o/r 9 quality) > "$T/out"
check "after-merge restarts only after ff to the checked commit, in the watched repository" '[ $? -eq 0 ] && [ "$(git -C "$T/am" rev-parse HEAD)" = "$M" ] && has "$T/out" "new loop o/r" && [ -d "$T/am/.orchestration/wt" ]'

# Move origin on fid-loop.sh's second fetch, after after-merge's verified ff.
fresh second-fetch
M=$(upstream am docs.md second-fetch)
answer "$P" 1 "MERGED $M 2026-12-14T15:00:00Z main"
answer "$R" 1 'completed success ci'
echo later > "$T/am-up/later"
git -C "$T/am-up" add later && git -C "$T/am-up" commit -qm later
REAL_GIT=$(command -v git)
ADVANCE=$T/am-up
export REAL_GIT ADVANCE
cat > "$T/bin/git" <<'EOF'
#!/bin/sh
case " $* " in
  *' fetch '*)
    n=$(($(cat "$STUB/fetch.count" 2>/dev/null || echo 0) + 1))
    echo "$n" > "$STUB/fetch.count"
    [ "$n" -ne 2 ] || "$REAL_GIT" -C "$ADVANCE" push -q origin main || exit 1 ;;
esac
exec "$REAL_GIT" "$@"
EOF
chmod +x "$T/bin/git"
(cd "$T/am" && LOOP_GH_REPO=o/r sh "$S/after-merge.sh" --loop .orchestration/wt E-1 o/r 9 quality) > "$T/out"
check "a branch moving during fid-loop's fetch prevents restart" '[ $? -eq 1 ] && has "$T/out" "moved on" && ! has "$T/out" "new loop" && [ "$(git -C "$T/am" rev-parse HEAD)" = "$M" ]'
rm "$T/bin/git"

### Loop changes must be read from git, even in a resumed watcher.
for change in many-files moved-out; do
  project "am-$change"
  checkout=$T/am-$change
  git clone -q "$T/am-$change.git" "$checkout-up"
  git -C "$checkout-up" checkout -qb topic
  if [ "$change" = many-files ]; then
    mkdir "$checkout-up/docs"
    n=0
    while [ "$n" -lt 101 ]; do
      echo doc > "$checkout-up/docs/$n.md"
      n=$((n + 1))
    done
    echo 'print("changed loop")' > "$checkout-up/loops/loop.py"
  else
    git -C "$checkout-up" mv loops/loop.py old-loop.py
  fi
  git -C "$checkout-up" add . && git -C "$checkout-up" commit -qm topic
  git -C "$checkout-up" checkout -q main
  git -C "$checkout-up" merge -q --no-ff -m merge topic
  git -C "$checkout-up" push -q origin main
  M=$(git -C "$checkout-up" rev-parse HEAD)
  git -C "$checkout" fetch -q origin
  git -C "$checkout" merge -q --ff-only origin/main
  fresh "merge-loop-$change"
  answer "$P" 1 "MERGED $M 2026-12-14T16:00:00Z main"
  answer "$R" 1 'completed success ci'
  (cd "$checkout" && sh "$S/after-merge.sh" --loop .orchestration/wt E-1 o/r 9 quality) > "$T/out" 2>&1
  check "resumed watcher detects a $change loop change against the merge's first parent" '[ $? -eq 1 ] && has "$T/out" "changed loops/" && [ "$(git -C "$checkout" rev-parse HEAD)" = "$M" ] && [ ! -d "$checkout/.orchestration/wt" ]'
  if [ "$change" = many-files ]; then
    check "large merge fixture has more than 100 changed files" '[ "$(git -C "$checkout" diff --name-only "$M^1" "$M" | wc -l)" -gt 100 ]'
  fi
done
project am-intervening
was=$(git -C "$T/am-intervening" rev-parse HEAD)
upstream am-intervening loops/loop.py 'print("intervening loop")' > /dev/null
M=$(upstream am-intervening docs.md documentation-only)
fresh intervening-loop
answer "$P" 1 "MERGED $M 2026-12-14T16:00:00Z main"
answer "$R" 1 'completed success ci'
(cd "$T/am-intervening" && sh "$S/after-merge.sh" --loop .orchestration/wt E-1 o/r 9 quality) > "$T/out" 2>&1
check "a documentation-only merge cannot restart past an intervening loop change" '[ $? -eq 1 ] && has "$T/out" "changed loops/" && [ "$(git -C "$T/am-intervening" rev-parse HEAD)" = "$was" ] && [ ! -d "$T/am-intervening/.orchestration/wt" ]'

# A shallow checkout has the watched commit, but cannot compare its parent.
git clone -q --depth 1 "file://$T/am-intervening.git" "$T/am-shallow"
fresh missing-merge-parent
answer "$P" 1 "MERGED $M 2026-12-14T16:00:00Z main"
answer "$R" 1 'completed success ci'
(cd "$T/am-shallow" && sh "$S/after-merge.sh" --loop .orchestration/wt E-1 o/r 9 quality) > "$T/out" 2>&1
check "a missing merge parent refuses comparison and restart" '[ $? -eq 1 ] && has "$T/out" "couldn.t compare.*first parent" && [ ! -d "$T/am-shallow/.orchestration/wt" ]'

project am-ignored
was=$(git -C "$T/am-ignored" rev-parse HEAD)
git clone -q "$T/am-ignored.git" "$T/am-ignored-up"
mkdir "$T/am-ignored-up/.orchestration" "$T/am-ignored/.orchestration"
echo incoming > "$T/am-ignored-up/.orchestration/log.md"
git -C "$T/am-ignored-up" add -f .orchestration/log.md
git -C "$T/am-ignored-up" commit -qm log
git -C "$T/am-ignored-up" push -q origin main
M=$(git -C "$T/am-ignored-up" rev-parse HEAD)
echo 'keep my run log' > "$T/am-ignored/.orchestration/log.md"
fresh ignored-run-log
answer "$P" 1 "MERGED $M 2026-12-14T16:00:00Z main"
answer "$R" 1 'completed success ci'
(cd "$T/am-ignored" && sh "$S/after-merge.sh" --loop .orchestration/wt E-1 o/r 9 quality) > "$T/out" 2>&1
check "fast-forward preserves an ignored .orchestration/log.md" '[ $? -eq 1 ] && has "$T/out" "fast-forward.*failed" && [ "$(cat "$T/am-ignored/.orchestration/log.md")" = "keep my run log" ] && [ "$(git -C "$T/am-ignored" rev-parse HEAD)" = "$was" ] && [ ! -d "$T/am-ignored/.orchestration/wt" ]'

project am-poison
project watcher-foreign
M=$(upstream am-poison docs.md watcher-isolation)
fresh watcher-git-isolation
answer "$P" 1 "MERGED $M 2026-12-14T16:00:00Z main"
answer "$R" 1 'completed success ci'
python3 -I - "$S/after-merge.sh" "$T/am-poison" "$T/watcher-foreign" "$M" <<'PY' > "$T/out" 2>&1
import os, pathlib, subprocess, sys
script, checkout, foreign, commit = sys.argv[1:]
root = pathlib.Path(foreign)
def snapshot():
    return {str(p.relative_to(root)): p.read_bytes() for p in root.rglob("*") if p.is_file()}
before = snapshot()
stub = root.parent / "watcher-git-bin"
stub.mkdir()
real_git = subprocess.check_output(["sh", "-c", "command -v git"], text=True).strip()
(stub / "git").write_text('#!/bin/sh\npython3 -I -c \'import os; assert not any(k.startswith("GIT_") for k in os.environ)\' || exit 99\nexec "$REAL_GIT" "$@"\n')
(stub / "git").chmod(0o755)
environment = dict(os.environ, GIT_DIR=str(root / ".git"), GIT_WORK_TREE=str(root),
                   GIT_COMMON_DIR=str(root / ".git"), GIT_INDEX_FILE=str(root / ".git/index"),
                   GIT_OBJECT_DIRECTORY=str(root / ".git/objects"), GIT_CALLER_SENTINEL="poison",
                   GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="remote.origin.url", GIT_CONFIG_VALUE_0="/nonexistent",
                   REAL_GIT=real_git, PATH=str(stub) + os.pathsep + os.environ["PATH"])
result = subprocess.run(["sh", script, "o/r", "9", "quality"], cwd=checkout,
                        env=environment, capture_output=True, text=True)
assert snapshot() == before, "watcher changed the foreign repository"
assert result.returncode == 0, result.stdout + result.stderr
assert subprocess.check_output([real_git, "-C", checkout, "rev-parse", "HEAD"], text=True).strip() == commit
print("watcher drops every inherited git setting before its first git call; foreign repository unchanged")
PY
check "after-merge isolates every git call under poisoned caller settings" '[ $? -eq 0 ] && has "$T/out" "foreign repository unchanged"'

### fid-loop.sh
project fl
cat > "$T/fl/loops/loop.py" <<'EOF'
import os
print("cwd", os.getcwd())
print("epic", os.environ["LOOP_EPIC"], "repo", os.environ["LOOP_GH_REPO"], "backlog", os.environ.get("LOOP_BACKLOG_EPIC"))
raise SystemExit(3)
EOF
git -C "$T/fl" commit -qam loop && git -C "$T/fl" push -q origin main
fresh loop-empty-pin
(cd "$T/fl" && LOOP_GH_REPO=o/r sh "$S/fid-loop.sh" --at '' .orchestration/wt/empty-pin E-current) > "$T/out" 2>&1
check "fid-loop refuses an empty explicit pin before starting" '[ $? -eq 2 ] && has "$T/out" "^Usage: fid-loop.sh " && [ ! -s "$STUB/gh.log" ] && [ ! -d "$T/fl/.orchestration/wt/empty-pin" ] && ! has "$T/out" "loop exit"'
fresh loop-hidden-untracked
pin=$(git -C "$T/fl" rev-parse HEAD)
git -C "$T/fl" config status.showUntrackedFiles no
echo local > "$T/fl/untracked"
(cd "$T/fl" && LOOP_GH_REPO=o/r sh "$S/fid-loop.sh" --at "$pin" .orchestration/wt/hidden E-current) > "$T/out" 2>&1
check "fid-loop refuses hidden untracked files at the pinned commit" '[ $? -eq 1 ] && has "$T/out" "no longer clean" && [ ! -d "$T/fl/.orchestration/wt/hidden" ] && ! has "$T/out" "loop exit"'
rm "$T/fl/untracked"
git -C "$T/fl" config --unset status.showUntrackedFiles
for currency in stale missing current; do
  fresh "epic-$currency"
  answer "fid-show-E-$currency" 1 "{\"result\":{\"issue\":{\"id\":\"E-$currency\"},\"epic_approval\":{\"state\":\"$currency\",\"at\":\"2026-12-14T09:00:00Z\"}}}"
  answer gh-repo-view-nameWithOwner 1 owner/proj
  (cd "$T/fl" && LOOP_BACKLOG_EPIC=B-1 sh "$S/fid-loop.sh" --when-approved ".orchestration/wt/$currency" "E-$currency") > "$T/out"
  rc=$?
  if [ "$currency" = current ]; then
    check "fid-loop starts for the current approval on the requested epic" '[ $rc -eq 3 ] && has "$T/out" "approved at 2026-12-14T09:00:00Z" && has "$T/out" "epic E-current repo owner/proj backlog B-1" && has "$T/out" "cwd $T/fl/.orchestration/wt/current"'
    check "fid-loop keeps its output" 'ls "$T/fl/.orchestration/out/" | grep -q "^loop-E-current-"'
  else
    check "fid-loop waits then stops for $currency approval on its distinct epic" '[ $rc -eq 1 ] && [ "$(cat "$STUB/fid-show-E-$currency.count")" -eq 3 ] && [ ! -d "$T/fl/.orchestration/wt/$currency" ]'
  fi
done
fresh approval-becomes-current
answer fid-show-E-wait 1 '{"result":{"issue":{"id":"E-wait"},"epic_approval":{"state":"stale","at":"2026-12-14T08:00:00Z"}}}'
answer fid-show-E-wait 2 '{"result":{"issue":{"id":"E-wait"},"epic_approval":{"state":"current","at":"2026-12-14T09:00:00Z"}}}'
(cd "$T/fl" && LOOP_GH_REPO=o/r sh "$S/fid-loop.sh" --when-approved .orchestration/wt/wait E-wait) > "$T/out"
check "fid-loop waits for a new current approval" '[ $? -eq 3 ] && [ "$(cat "$STUB/fid-show-E-wait.count")" -eq 2 ]'
mkdir -p "$T/fl/plain" "$T/fl/.orchestration/wt/current/child"
project foreign
for path in . plain .orchestration/wt/current/child "$T/foreign"; do
  fresh "invalid-wt-$(echo "$path" | tr '/' '-')"
  (cd "$T/fl" && LOOP_GH_REPO=o/r sh "$S/fid-loop.sh" "$path" E-current) > "$T/out" 2>&1
  check "fid-loop refuses non-build-worktree $path" '[ $? -eq 1 ] && ! has "$T/out" "loop exit" && [ "$(git -C "$T/fl" symbolic-ref --short HEAD)" = main ]'
done
fresh reuse-wt
(cd "$T/fl" && LOOP_GH_REPO=o/r sh "$S/fid-loop.sh" .orchestration/wt/current E-current) > "$T/out"
check "fid-loop reuses a registered worktree of the same repo" '[ $? -eq 3 ] && has "$T/out" "epic E-current"'
fresh loop-status-failed
REAL_GIT=$(command -v git)
export REAL_GIT
cat > "$T/bin/git" <<'EOF'
#!/bin/sh
case " $* " in *' status --porcelain '*) exit 1 ;; esac
exec "$REAL_GIT" "$@"
EOF
chmod +x "$T/bin/git"
pin=$(git -C "$T/fl" rev-parse HEAD)
(cd "$T/fl" && LOOP_GH_REPO=o/r sh "$S/fid-loop.sh" --at "$pin" .orchestration/wt/current E-current) > "$T/out" 2>&1
check "fid-loop refuses a failed status read before restart" '[ $? -eq 1 ] && has "$T/out" "couldn.t read main checkout status" && ! has "$T/out" "loop exit"'
rm "$T/bin/git"

# Run the real loop's review checkout, with its fid/agent calls replaced.
# An unregistered review folder used to send checkout --detach to main.
project review-integration
cat > "$T/review-integration/loops/loop.py" <<'PY'
import importlib.util, os, sys
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("real_loop", os.environ["ORCH_LOOP_SOURCE"])
loop = importlib.util.module_from_spec(spec)
spec.loader.exec_module(loop)
loop.next_work = lambda *a, **k: {"kind": "review", "task": {"id": "TASK-1"}, "hold": {"id": "HLD-1"}, "review": {"stream": "primary", "handoff": {"id": "HOF-1", "head": loop.run(os.getcwd(), "git", "rev-parse", "HEAD")}}}
loop.done = lambda *a: None
def stop_after_checkout(*args):
    assert not any(name.startswith("GIT_") for name in os.environ), "loop inherited git settings"
    print("real review checkout reached", flush=True)
    raise SystemExit(3)
loop.agent = stop_after_checkout
loop.main()
PY
git -C "$T/review-integration" commit -qam review-probe && git -C "$T/review-integration" push -q origin main
ORCH_LOOP_SOURCE=$here/loops/loop.py
export ORCH_LOOP_SOURCE
mkdir -p "$T/review-integration/.orchestration/build-review" "$T/review-integration/plain-review"
git -C "$T/review-integration" worktree add -q --detach "$T/review-integration/.orchestration/registered" HEAD
git -C "$T/review-integration" worktree add -q --detach "$T/review-integration/.orchestration/build" HEAD
for path in default "$T/review-integration/plain-review" "$T/review-integration" "$T/review-integration/.orchestration/build" "$T/foreign" "$T/review-integration/.orchestration/registered"; do
  fresh "review-wt-$(echo "$path" | tr '/' '-')"
  if [ "$path" = default ]; then
    (cd "$T/review-integration" && LOOP_GH_REPO=o/r sh "$S/fid-loop.sh" .orchestration/build E-current) > "$T/out" 2>&1
  else
    (cd "$T/review-integration" && LOOP_GH_REPO=o/r LOOP_REVIEW_WORKTREE=$path sh "$S/fid-loop.sh" .orchestration/build E-current) > "$T/out" 2>&1
  fi
  rc=$?
  if [ "$path" = "$T/review-integration/.orchestration/registered" ]; then
    check "real loop reviews in a registered distinct worktree" '[ $rc -eq 3 ] && has "$T/out" "real review checkout reached"'
  else
    check "invalid review worktree $path stops the real loop" '[ $rc -eq 1 ] && ! has "$T/out" "real review checkout reached"'
  fi
  check "main checkout stays on its branch for review path $path" '[ "$(git -C "$T/review-integration" symbolic-ref --short HEAD)" = main ]'
done
fresh review-integration-poisoned
(cd "$T/review-integration" && GIT_DIR=$T/foreign/.git GIT_WORK_TREE=$T/foreign \
  GIT_COMMON_DIR=$T/foreign/.git GIT_INDEX_FILE=$T/foreign/.git/index \
  GIT_OBJECT_DIRECTORY=$T/foreign/.git/objects GIT_CALLER_SENTINEL=poison \
  GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=remote.origin.url GIT_CONFIG_VALUE_0=/nonexistent \
  LOOP_GH_REPO=o/r LOOP_REVIEW_WORKTREE=$T/review-integration/.orchestration/registered \
  sh "$S/fid-loop.sh" .orchestration/build E-current) > "$T/out" 2>&1
check "real review checkout runs without inherited git settings under a poisoned caller" '[ $? -eq 3 ] && has "$T/out" "real review checkout reached" && [ "$(git -C "$T/review-integration" symbolic-ref --short HEAD)" = main ] && [ "$(git -C "$T/foreign" symbolic-ref --short HEAD)" = main ] && [ -z "$(git -C "$T/foreign" status --porcelain)" ]'
(cd "$T/fl" && sh "$S/fid-loop.sh" wt3 'E-1;drop') > "$T/out" 2>&1
check "fid-loop refuses an invalid epic ID" '[ $? -eq 2 ]'

### fid-judge.sh
fresh judge-merge
answer fid-sql 1 '[{"verdict":"MERGE"}]'
sh "$S/fid-judge.sh" HOF-abc123 > "$T/out"
check "fid-judge passes only MERGE" '[ $? -eq 0 ] && [ "$(cat "$T/out")" = MERGE ]'
check "fid-judge reads the judge stream for that hand-off" "has \"\$STUB/fid.log\" \"handoff_id = 'HOF-abc123' and json_extract(record_json, '\\\$.stream') = 'judge'\""
fresh judge-hold
answer fid-sql 1 '[{"verdict":"HOLD"}]'
sh "$S/fid-judge.sh" HOF-abc123 > "$T/out"
check "fid-judge stops on HOLD" '[ $? -eq 1 ] && [ "$(cat "$T/out")" = HOLD ]'
fresh judge-none
answer fid-sql 1 '[]'
sh "$S/fid-judge.sh" HOF-abc123 > "$T/out"
check "fid-judge stops when the judge recorded nothing" '[ $? -eq 1 ] && [ "$(cat "$T/out")" = none ]'
fresh judge-fail
answer fid-sql 1 '' 1
sh "$S/fid-judge.sh" HOF-abc123 > "$T/out"
check "fid-judge stops when fid sql fails" '[ $? -eq 1 ] && has "$T/out" "fid sql failed"'
sh "$S/fid-judge.sh" "HOF-1' or '1'='1" > "$T/out" 2>&1
check "fid-judge refuses a hand-off ID that isn't one" '[ $? -eq 2 ]'

### fid-copy.sh
project fc
L=$T/fc/.git/fid
mkdir -p "$L/journal" && echo '{"event":1}' > "$L/journal/2026-12-14.jsonl" && echo db > "$L/fid.sqlite"
touch "$L/write.lock"
(cd "$T/fc" && sh "$S/fid-copy.sh" "$T/copy") > "$T/out"
check "fid-copy refuses while the ledger is being written" '[ $? -eq 1 ] && [ ! -e "$T/copy" ]'
rm "$L/write.lock"
python3 -I - "$S/fid-copy.sh" "$T/fc" <<'PY' > "$T/out" 2>&1
import os, pathlib, stat, subprocess, sys
script, repository = sys.argv[1:]
root = pathlib.Path(repository)
def snapshot():
    result = {}
    for parent, dirs, files in os.walk(root, followlinks=False):
        for name in dirs + files:
            path = pathlib.Path(parent) / name
            mode = path.lstat().st_mode
            value = os.readlink(path) if stat.S_ISLNK(mode) else path.read_bytes() if stat.S_ISREG(mode) else None
            result[str(path.relative_to(root))] = (mode, value)
    return result
for relative in (".git/fid/copy", ".git/new-parent/copy", ".git/new-parent/../../copy",
                 ".git/fid/../copy"):
    before = snapshot()
    destination = root / relative
    result = subprocess.run(["sh", script, str(destination)], cwd=root, capture_output=True, text=True,
                            timeout=20)
    assert snapshot() == before, f"copy changed its source for {relative}"
    reason = "copy path contains '..'" if ".." in destination.parts else "outside the git common directory"
    assert result.returncode == 1 and reason in result.stdout + result.stderr, result.stdout + result.stderr
    assert not destination.exists()
print("destinations inside git metadata or containing '..' refuse without changing any source entry")
PY
check "fid-copy refuses git metadata and '..' paths before any source entry changes" '[ $? -eq 0 ] && has "$T/out" "without changing any source entry"'
REAL_GIT=$(command -v git)
REAL_CP=$(command -v cp)
LIVE_LEDGER=$L
export REAL_GIT REAL_CP LIVE_LEDGER
for copy_race in copied-lock journal-change active-source; do
  export copy_race
  cat > "$T/bin/git" <<'EOF'
#!/bin/sh
case " $* " in *' clone '*)
  touch "$LIVE_LEDGER/write.lock"
  if [ "$copy_race" = journal-change ]; then
    echo '{"event":2}' >> "$LIVE_LEDGER/journal/2026-12-14.jsonl"
    rm "$LIVE_LEDGER/write.lock"
  elif [ "$copy_race" = active-source ]; then
    rm "$LIVE_LEDGER/write.lock"
  fi ;;
esac
exec "$REAL_GIT" "$@"
EOF
  cat > "$T/bin/cp" <<'EOF'
#!/bin/sh
"$REAL_CP" "$@" || exit 1
case $copy_race in
  copied-lock) rm "$LIVE_LEDGER/write.lock" ;;
  active-source) touch "$LIVE_LEDGER/write.lock" ;;
esac
EOF
  chmod +x "$T/bin/git" "$T/bin/cp"
  (cd "$T/fc" && sh "$S/fid-copy.sh" "$T/copy-race-$copy_race" sh -c 'echo RAN > "$1"' sh "$T/race-command") > "$T/out" 2>&1
  rc=$?
  if [ "$copy_race" = journal-change ]; then reason='journal changed'; else reason='being written during'; fi
  check "fid-copy refuses $copy_race after the first lock check" '[ $rc -eq 1 ] && has "$T/out" "$reason" && [ ! -e "$T/race-command" ]'
  rm -f "$L/write.lock"
  echo '{"event":1}' > "$L/journal/2026-12-14.jsonl"
  rm "$T/bin/git" "$T/bin/cp"
done
mkdir "$T/sentinel-bin"
cat > "$T/sentinel-bin/gh" <<'EOF'
#!/bin/sh
echo reached > "$GH_SENTINEL"
EOF
chmod +x "$T/sentinel-bin/gh"
(cd "$T/fc" && PATH=$T/sentinel-bin:$PATH GH_SENTINEL=$T/escaped-gh sh "$S/fid-copy.sh" "$T/copy:colon" gh pr list) > "$T/out" 2>&1
check "fid-copy refuses colon paths before setup or an outside gh can run" '[ $? -eq 1 ] && has "$T/out" "copy path contains" && [ ! -e "$T/copy:colon" ] && [ ! -e "$T/escaped-gh" ]'
mkdir "$T/caller:colon"
(cd "$T/caller:colon" && PATH=$T/sentinel-bin:$PATH GH_SENTINEL=$T/escaped-gh sh "$S/fid-copy.sh" relative-copy gh pr list) > "$T/out" 2>&1
check "fid-copy checks colons in the absolute path of a relative destination" '[ $? -eq 1 ] && has "$T/out" "copy path contains" && [ ! -e "$T/caller:colon/relative-copy" ] && [ ! -e "$T/escaped-gh" ]'
(cd "$T/fc" && sh "$S/fid-copy.sh" "$T/copy" sh -c 'cat .git/fid/journal/*.jsonl; echo "config=$XDG_CONFIG_HOME cache=$XDG_CACHE_HOME"; gh pr list; echo "gh exit $?"') > "$T/out" 2>&1
check "fid-copy copies the ledger and runs the command there" 'has "$T/out" "{\"event\":1}"'
check "fid-copy isolates fid's config and cache" 'has "$T/out" "config=$T/copy/config cache=$T/copy/cache"'
check "fid-copy disables gh" 'has "$T/out" "gh is disabled" && has "$T/out" "gh exit 1"'
check "fid-copy disables pushes" '! git -C "$T/copy/repo" push -q origin main 2> /dev/null'
check "fid-copy leaves the live ledger alone" '[ "$(cat "$L/fid.sqlite")" = db ] && [ -z "$(git -C "$T/fc" status --porcelain)" ]'
printf 'rehearsal input\n' | (cd "$T/fc" && sh "$S/fid-copy.sh" "$T/copy-stdin" sh -c 'read -r line && echo "received: $line"') > "$T/out" 2>&1
check "fid-copy preserves command stdin through git isolation" '[ $? -eq 0 ] && has "$T/out" "received: rehearsal input"'

# Exercise the copy script itself under inherited git overrides. Snapshot
# every source entry (including index, config, objects and ledger) even
# when the command or the isolation check fails.
python3 -I - "$S/fid-copy.sh" "$T/fc" "$T" <<'PY' > "$T/copy-poison-out" 2>&1
import os, pathlib, stat, subprocess, sys
script, repository, temporary = sys.argv[1:]
root, scratch = pathlib.Path(repository), pathlib.Path(temporary)
def snapshot():
    result = {}
    for parent, dirs, files in os.walk(root, followlinks=False):
        for name in dirs + files:
            p = pathlib.Path(parent) / name
            mode = p.lstat().st_mode
            value = os.readlink(p) if stat.S_ISLNK(mode) else p.read_bytes() if stat.S_ISREG(mode) else None
            result[str(p.relative_to(root))] = (mode, value)
    return result
poisons = [
    {"GIT_DIR": str(root / ".git")},
    {"GIT_INDEX_FILE": str(root / ".git/index")},
    {"GIT_DIR": str(root / ".git"), "GIT_WORK_TREE": str(root),
     "GIT_COMMON_DIR": str(root / ".git"), "GIT_INDEX_FILE": str(root / ".git/index"),
     "GIT_OBJECT_DIRECTORY": str(root / ".git/objects"), "GIT_CALLER_SENTINEL": "poison",
     "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "remote.origin.pushurl",
     "GIT_CONFIG_VALUE_0": "poison"},
]
for i, poison in enumerate(poisons):
    for failure in (False, True):
        before = snapshot()
        destination = scratch / f"poison-copy-{i}-{failure}"
        command = 'git rm -q f && echo copy > .git/fid/canary; exit ' + ('7' if failure else '0')
        result = subprocess.run(["sh", script, str(destination), "sh", "-c", command], cwd=root,
                                env=dict(os.environ, **poison), capture_output=True, text=True)
        assert snapshot() == before, f"source changed with {poison}, failure={failure}"
        assert result.returncode == (7 if failure else 0), result.stdout + result.stderr
        assert (destination / "repo/.git/fid/canary").is_file()
# A failed setup must be equally isolated. Make the push-disable step lie.
bin_dir = scratch / "copy-failing-bin"
bin_dir.mkdir()
real_git = subprocess.check_output(["sh", "-c", "command -v git"], text=True).strip()
(bin_dir / "git").write_text('#!/bin/sh\ncase " $* " in *" remote set-url --push "*) exit 0 ;; esac\nexec "$REAL_GIT" "$@"\n')
(bin_dir / "git").chmod(0o755)
before = snapshot()
env = dict(os.environ, **poisons[2], REAL_GIT=real_git, PATH=str(bin_dir) + os.pathsep + os.environ["PATH"])
result = subprocess.run(["sh", script, str(scratch / "poison-copy-setup-failed"), "sh", "-c", "echo RAN"],
                        cwd=root, env=env, capture_output=True, text=True)
assert result.returncode == 1 and "isolation failed" in result.stdout, result.stdout + result.stderr
assert snapshot() == before, "failed setup changed the source"
print("copy script preserves every source entry under git overrides, including failures")
PY
check "fid-copy itself isolates inherited git settings on success and failure" '[ $? -eq 0 ] && has "$T/copy-poison-out" "preserves every source entry"'

# Diverging local-only branches must never become the copy's origin/*.
git -C "$T/fc" checkout -qb topic
echo topic > "$T/fc/topic"
git -C "$T/fc" add topic && git -C "$T/fc" commit -qm topic
git -C "$T/fc" branch local-only
(cd "$T/fc" && sh "$S/fid-copy.sh" "$T/copy-topic") > "$T/out" 2>&1
rc=$?
source_refs=$(git -C "$T/fc" for-each-ref --format='%(refname) %(objectname) %(symref)' refs/remotes/)
copy_refs=$(git -C "$T/copy-topic/repo" for-each-ref --format='%(refname) %(objectname) %(symref)' refs/remotes/)
check "ledger copy reproduces remote refs and default branch from a diverging topic" '[ $rc -eq 0 ] && [ "$source_refs" = "$copy_refs" ] && [ "$(git -C "$T/copy-topic/repo" symbolic-ref refs/remotes/origin/HEAD)" = refs/remotes/origin/main ] && ! git -C "$T/copy-topic/repo" show-ref --verify --quiet refs/remotes/origin/local-only'
git -C "$T/fc" checkout -q main

for link in root directory file; do
  target=$T/ledger-link-$link
  case $link in
    root) mv "$L" "$target"; ln -s "$target" "$L" ;;
    directory) ln -s "$L/journal" "$L/linked-journal" ;;
    file) ln -s "$L/fid.sqlite" "$L/linked-db" ;;
  esac
  (cd "$T/fc" && sh "$S/fid-copy.sh" "$T/copy-ledger-link-$link" sh -c 'echo canary > .git/fid/canary') > "$T/out" 2>&1
  rc=$?
  case $link in
    root) rm "$L"; mv "$target" "$L" ;;
    directory) rm "$L/linked-journal" ;;
    file) rm "$L/linked-db" ;;
  esac
  check "fid-copy refuses an escaping ledger $link link before command" '[ $rc -eq 1 ] && has "$T/out" "link outside the copy" && [ ! -e "$L/canary" ]'
done
ln -s journal "$L/internal-journal"
(cd "$T/fc" && sh "$S/fid-copy.sh" "$T/copy-ledger-internal-link" sh -c 'echo copy > .git/fid/internal-journal/new') > "$T/out" 2>&1
check "fid-copy permits ledger links contained by the copy" '[ $? -eq 0 ] && [ -f "$T/copy-ledger-internal-link/repo/.git/fid/journal/new" ] && [ ! -e "$L/journal/new" ]'
rm "$L/internal-journal"
project fc-link-target
mkdir -p "$T/fc-link-target/.git/fid" "$T/fc-link-target/tracked-links"
echo live > "$T/fc-link-target/.git/fid/live"
ln -s "$T/fc-link-target/.git/fid/live" "$T/fc-link-target/tracked-links/outside"
git -C "$T/fc-link-target" add tracked-links && git -C "$T/fc-link-target" commit -qm links
ln -s ../../tracked-links "$T/fc-link-target/.git/fid/checkout-links"
(cd "$T/fc-link-target" && sh "$S/fid-copy.sh" "$T/copy-ledger-indirect-link" sh -c 'echo changed > .git/fid/checkout-links/outside') > "$T/out" 2>&1
check "fid-copy checks inside directory-link targets for escaping links" '[ $? -eq 1 ] && has "$T/out" "link outside the copy" && [ "$(cat "$T/fc-link-target/.git/fid/live")" = live ]'
mkdir "$T/other" && echo x > "$T/other/x"
(cd "$T/fc" && sh "$S/fid-copy.sh" "$T/other") > "$T/out"
check "fid-copy refuses a directory that holds something else" '[ $? -eq 1 ]'
mkdir "$T/interrupted" "$T/interrupted/repo"
(cd "$T/fc" && sh "$S/fid-copy.sh" "$T/interrupted" sh -c 'echo RAN > "$1"' sh "$T/ran-copy") > "$T/out" 2>&1
check "fid-copy refuses an interrupted first copy" '[ $? -eq 1 ] && [ ! -e "$T/ran-copy" ]'
mkdir "$T/empty-copy"
(cd "$T/fc" && sh "$S/fid-copy.sh" "$T/empty-copy") > "$T/out" 2>&1
check "fid-copy refuses even an existing empty directory" '[ $? -eq 1 ]'
mkdir "$T/linked-repo"
ln -s "$T/fc" "$T/linked-repo/repo"
(cd "$T/fc" && sh "$S/fid-copy.sh" "$T/linked-repo" sh -c 'echo canary > .git/fid/canary') > "$T/out" 2>&1
check "fid-copy refuses an existing repo link without touching the source ledger" '[ $? -eq 1 ] && [ ! -e "$L/canary" ]'
ln -s "$T/fc" "$T/linked-parent"
ln -s "$T/absent" "$T/broken-copy"
for path in "$T/linked-parent/new-copy" "$T/broken-copy"; do
  (cd "$T/fc" && sh "$S/fid-copy.sh" "$path" sh -c 'echo canary > .git/fid/canary') > "$T/out" 2>&1
  check "fid-copy refuses a link in $path" '[ $? -eq 1 ] && [ ! -e "$T/fc/new-copy" ] && [ ! -e "$L/canary" ]'
done
fresh isolation-command
(cd "$T/fc" && sh "$S/fid-copy.sh" "$T/isolated-command" sh -c '
  [ "$XDG_CONFIG_HOME" = "$1/config" ] && [ -z "$(ls -A "$XDG_CONFIG_HOME")" ] || exit 1
  [ "$(git remote get-url --push origin)" = /pushes-are-disabled-in-a-ledger-copy ] || exit 1
  echo canary > .git/fid/canary
' sh "$T/isolated-command") > "$T/out" 2>&1
check "fid-copy command sees a separate ledger, disabled push and empty config" '[ $? -eq 0 ] && [ -e "$T/isolated-command/repo/.git/fid/canary" ] && [ ! -e "$L/canary" ]'
REAL_GIT=$(command -v git)
export REAL_GIT
cat > "$T/bin/git" <<'EOF'
#!/bin/sh
case " $* " in *' remote set-url --push '*) exit 0 ;; esac
exec "$REAL_GIT" "$@"
EOF
chmod +x "$T/bin/git"
(cd "$T/fc" && sh "$S/fid-copy.sh" "$T/isolation-failed" sh -c 'echo canary > .git/fid/canary') > "$T/out" 2>&1
check "fid-copy checks isolation before running a command" '[ $? -eq 1 ] && has "$T/out" "isolation failed" && [ ! -e "$T/isolation-failed/repo/.git/fid/canary" ]'
rm "$T/bin/git"

### Caller isolation: run the entire suite under poisoned git settings.
mkdir "$T/allocation-bin" "$T/allocation-caller"
echo keep > "$T/allocation-caller/sentinel"
cat > "$T/allocation-bin/mktemp" <<'EOF'
#!/bin/sh
case $ALLOCATION_RESULT in
  failed-empty) exit 1 ;;
  failed-path) echo "$PWD"; exit 1 ;;
  empty) exit 0 ;;
esac
EOF
chmod +x "$T/allocation-bin/mktemp"
# Stop just after the real allocation/trap setup. Running the whole suite
# here would recurse if the allocation guard were removed by a mutation.
sed -n '1,/^trap .*EXIT/p' "$here/tests/orchestrate_scripts_test.sh" > "$T/allocation-probe.sh"
echo 'exit 1' >> "$T/allocation-probe.sh"
for allocation in failed-empty failed-path empty; do
  (cd "$T/allocation-caller" && ALLOCATION_RESULT=$allocation PATH=$T/allocation-bin:$PATH sh "$T/allocation-probe.sh") > "$T/out" 2>&1
  check "suite leaves caller untouched after $allocation allocation" '[ $? -eq 1 ] && [ "$(cat "$T/allocation-caller/sentinel")" = keep ] && [ "$(ls -A "$T/allocation-caller")" = sentinel ]'
done
python3 -I - "$here/tests/orchestrate_scripts_test.sh" "$T" <<'PY' > "$T/setup-out" 2>&1
import os, pathlib, subprocess, sys
script, temporary = sys.argv[1:]
root = pathlib.Path(temporary)
source = pathlib.Path(script).read_text()
setup = source[:source.index("\nfresh()")]
colon = root / "setup:colon"
colon.mkdir()
link = root / "setup-colon-link"
link.symlink_to(colon, target_is_directory=True)
for directory in (colon, link):
    result = subprocess.run(["sh", "-c", setup, script, "--isolated"],
                            env=dict(os.environ, TMPDIR=str(directory)), capture_output=True, text=True)
    assert result.returncode == 1 and "scratch root contains ':'" in result.stderr, result.stdout + result.stderr
    assert not list(colon.iterdir()), "scratch allocation was not cleaned up"
for command in ("gh", "fid"):
    outside = root / f"setup-outside-{command}"
    outside.mkdir()
    sentinel = outside / "called"
    (outside / command).write_text('#!/bin/sh\necho called > "$STUB_SENTINEL"\n')
    (outside / command).chmod(0o755)
    shadowed = setup.replace("\nexport PATH\n", "\nexport PATH\nPATH=$STUB_WRONG_BIN:$PATH\n", 1)
    assert shadowed != setup
    result = subprocess.run(["sh", "-c", shadowed, script, "--isolated"],
                            env=dict(os.environ, STUB_WRONG_BIN=str(outside), STUB_SENTINEL=str(sentinel)),
                            capture_output=True, text=True)
    assert result.returncode == 1 and "must resolve to the scratch stubs" in result.stderr, result.stdout + result.stderr
    assert not sentinel.exists(), f"outside {command} was called"
print("suite rejects colon scratch roots and shadowed gh/fid before running a command")
PY
check "suite rejects resolved colon roots and verifies both stub paths before running" '[ $? -eq 0 ] && has "$T/setup-out" "before running a command"'
if [ "${1:-}" != --no-caller-probe ]; then
  project caller
  python3 -I - "$here/tests/orchestrate_scripts_test.sh" "$T/caller" <<'PY' > "$T/isolation-out" 2>&1
import os, pathlib, subprocess, sys
script, repository = sys.argv[1:]
root = pathlib.Path(repository)
caller_home = root.parent / "caller-home"
caller_xdg = root.parent / "caller-config"
hooks = root.parent / "caller-hooks"
for path in (caller_home, caller_xdg / "git", hooks):
    path.mkdir(parents=True)
sentinel = root.parent / "caller-hook-ran"
(hooks / "post-checkout").write_text('#!/bin/sh\necho ran >> "$CALLER_HOOK_SENTINEL"\n')
(hooks / "post-checkout").chmod(0o755)
config = f'[core]\n\thooksPath = {hooks}\n'
(caller_home / ".gitconfig").write_text(config)
(caller_xdg / "git/config").write_text(config)
poison = root.parent / "poison.gitconfig"
poison.write_text('[commit]\n\tgpgsign = true\n[gpg]\n\tprogram = /nonexistent/signing\n')
environment = dict(os.environ, HOME=str(caller_home), XDG_CONFIG_HOME=str(caller_xdg),
                   CALLER_HOOK_SENTINEL=str(sentinel), GIT_DIR=str(root / ".git"), GIT_WORK_TREE=str(root),
                   GIT_COMMON_DIR=str(root / ".git"), GIT_INDEX_FILE=str(root / ".git/index"),
                   GIT_OBJECT_DIRECTORY=str(root / ".git/objects"), GIT_CALLER_SENTINEL="inherited",
                   GIT_CONFIG_GLOBAL=str(poison), GIT_CONFIG_SYSTEM=str(poison), GIT_CONFIG_NOSYSTEM="0",
                   GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="commit.gpgsign", GIT_CONFIG_VALUE_0="true")
def snapshot():
    return {str(p.relative_to(root)): p.read_bytes() for p in root.rglob("*") if p.is_file()}
before = snapshot()
result = subprocess.run(["sh", script, "--no-caller-probe"], cwd=root, env=environment,
                        capture_output=True, text=True)
assert snapshot() == before, "suite changed the caller's repository"
assert result.returncode == 0, result.stdout + result.stderr
assert not sentinel.exists(), "suite ran the caller's global post-checkout hook"
print("caller repository unchanged; global hook did not run; nested suite passed")
PY
  check "suite drops caller git settings and global hooks, changing no caller file or object" '[ $? -eq 0 ] && has "$T/isolation-out" "caller repository unchanged; global hook did not run"'
fi

### Usage lines
for f in "$S"/*.sh; do
  sh "$f" > "$T/out" 2>&1
  check "$(basename "$f") prints its usage line without arguments" '[ $? -eq 2 ] && head -n 1 "$T/out" | grep -q "^Usage: $(basename "$f") "'
done

python3 -I "$S/fid-approval.py" > "$T/out" 2>&1
check "Python approval helper documents arguments and stdin" '[ $? -eq 2 ] && has "$T/out" "^Usage: python3 fid-approval.py" && has "$T/out" "stdin"'

echo "$pass passed, $fail failed"
[ "$fail" -eq 0 ]
