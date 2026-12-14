#!/bin/sh
# Usage: sh tests/orchestrate_scripts_test.sh
#
# Tests skills/orchestrate/scripts/ against scratch git repositories, with
# stub gh and fid on PATH. Needs only POSIX sh, git 2.38 or later and
# python3; it touches no real repository, ledger or network.
set -u

here=$(cd "$(dirname "$0")/.." && pwd)
S=$here/skills/orchestrate/scripts
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
cd "$T" || exit 1
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_COMMON_DIR
GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
GIT_AUTHOR_NAME=test GIT_AUTHOR_EMAIL=test@invalid GIT_COMMITTER_NAME=test GIT_COMMITTER_EMAIL=test@invalid
export GIT_CONFIG_GLOBAL GIT_CONFIG_NOSYSTEM GIT_AUTHOR_NAME GIT_AUTHOR_EMAIL GIT_COMMITTER_NAME GIT_COMMITTER_EMAIL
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
prev=
for a in "$@"; do [ "$prev" = --json ] && key="$key-$a"; prev=$a; done
printf '%s\n' "$*" >> "$STUB/gh.log"
n=$(($(cat "$STUB/$key.count" 2>/dev/null || echo 0) + 1))
echo "$n" > "$STUB/$key.count"
while [ "$n" -gt 0 ] && [ ! -e "$STUB/$key.$n" ]; do n=$((n - 1)); done
[ "$n" -gt 0 ] || { echo "stub gh: no answer for $key" >&2; exit 99; }
cat "$STUB/$key.$n"
exit "$(cat "$STUB/$key.$n.rc" 2>/dev/null || echo 0)"
EOF
sed 's/key="gh-\$1-\$2"/key="fid-$1"/; s/gh\.log/fid.log/; s/stub gh/stub fid/' "$T/bin/gh" > "$T/bin/fid"
chmod +x "$T/bin/gh" "$T/bin/fid"
PATH=$T/bin:$PATH
export PATH

fresh() { STUB=$T/stub-$1; mkdir -p "$STUB"; : > "$STUB/gh.log"; : > "$STUB/fid.log"; export STUB; }
answer() { printf '%s\n' "$3" > "$STUB/$1.$2"; [ -z "${4:-}" ] || echo "$4" > "$STUB/$1.$2.rc"; }

# A project with a bare origin, one commit on main and loops/.
project() {
  git init -q --bare -b main "$T/$1.git"
  git clone -q "$T/$1.git" "$T/$1" 2> /dev/null
  mkdir -p "$T/$1/loops"
  printf 'print("stub loop")\n' > "$T/$1/loops/loop.py"
  echo one > "$T/$1/f"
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

### post-once.sh
fresh post
echo body > "$T/c.md"
answer gh-pr-comment 1 https://example.invalid/c/1
sh "$S/post-once.sh" o/r 7 "$T/c.md" > "$T/out"
check "post-once posts and records the URL" '[ $? -eq 0 ] && has "$T/c.md.posted" "/c/1" && [ "$(wc -l < "$STUB/gh.log")" -eq 1 ]'
check "post-once passes the repo, PR and file" 'has "$STUB/gh.log" "pr comment 7 --repo o/r --body-file $T/c.md"'
sh "$S/post-once.sh" o/r 7 "$T/c.md" > "$T/out"
check "post-once posts nothing the second time" '[ $? -eq 0 ] && [ "$(wc -l < "$STUB/gh.log")" -eq 1 ] && has "$T/out" already'
fresh post-fail
echo body > "$T/c2.md"
answer gh-pr-comment 1 '' 1
sh "$S/post-once.sh" o/r 7 "$T/c2.md" > "$T/out" 2>&1
check "post-once records nothing when gh fails" '[ $? -eq 1 ] && [ ! -e "$T/c2.md.posted" ]'

### rehearse.sh
git init -q -b main "$T/rh"
( cd "$T/rh" && printf 'a\nb\n' > f && git add f && git commit -qm base &&
  git checkout -qb p1 && printf 'A\nb\n' > f && git commit -qam p1 &&
  git checkout -q main && git checkout -qb p2 && printf 'X\nb\n' > f && git commit -qam p2 &&
  git checkout -q main && git checkout -qb p3 && echo g > g && git add g && git commit -qm p3 && git checkout -q main )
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

### merge-when-green.sh
H=1111111111111111111111111111111111111111
K=gh-pr-view-headRefOid,statusCheckRollup
fresh green
answer $K 1 "$H
PENDING tests"
answer $K 2 "$H
SUCCESS tests
SKIPPED reuse"
answer gh-pr-merge 1 ''
answer gh-pr-view-mergeCommit 1 abc123
answer gh-pr-comment 1 https://example.invalid/c/2
sh "$S/merge-when-green.sh" o/r 9 $H --merge 'Merged by the orchestrator on P'"'"'s delegation of 2026-12-05.' > "$T/out"
check "merge-when-green waits for checks, then merges pinned to the head" \
  '[ $? -eq 0 ] && has "$STUB/gh.log" "pr merge 9 --repo o/r --merge --match-head-commit $H --body Merged by the orchestrator" && has "$T/out" "merged #9 at abc123"'
check "merge-when-green comments with the prefix" 'has "$STUB/gh.log" "pr comment 9 --repo o/r --body Merged by the orchestrator on P.s delegation of 2026-12-05. Merged at abc123"'
fresh moved
answer $K 1 "2222222222222222222222222222222222222222
SUCCESS tests"
sh "$S/merge-when-green.sh" o/r 9 $H --merge prefix > "$T/out"
check "merge-when-green refuses a head that moved" '[ $? -eq 1 ] && ! has "$STUB/gh.log" "pr merge" && has "$T/out" "not the reviewed"'
for state in FAILURE CANCELLED TIMED_OUT ACTION_REQUIRED ERROR UNKNOWN; do
  fresh "red-$state"
  answer $K 1 "$H
SUCCESS lint
$state tests"
  sh "$S/merge-when-green.sh" o/r 9 $H --squash prefix > "$T/out"
  check "merge-when-green refuses a check that ended $state" '[ $? -eq 1 ] && ! has "$STUB/gh.log" "pr merge" && has "$T/out" "$state tests"'
done
fresh none
answer $K 1 "$H"
ORCH_WAIT=3 sh "$S/merge-when-green.sh" o/r 9 $H --merge prefix > "$T/out"
check "merge-when-green refuses when no checks run" '[ $? -eq 1 ] && ! has "$STUB/gh.log" "pr merge" && [ "$(cat "$STUB/$K.count")" -eq 3 ]'
fresh stuck
answer $K 1 "$H
PENDING tests"
ORCH_WAIT=3 sh "$S/merge-when-green.sh" o/r 9 $H --merge prefix > "$T/out"
check "merge-when-green gives up on checks that never finish" '[ $? -eq 1 ] && ! has "$STUB/gh.log" "pr merge" && has "$T/out" "still running"'
fresh refused
answer $K 1 "$H
SUCCESS tests"
answer gh-pr-merge 1 '' 1
sh "$S/merge-when-green.sh" o/r 9 $H --rebase prefix > "$T/out"
check "merge-when-green reports a refused merge, with no body for --rebase" \
  '[ $? -eq 1 ] && has "$STUB/gh.log" "pr merge 9 --repo o/r --rebase --match-head-commit $H\$" && ! has "$STUB/gh.log" "pr comment"'
fresh unread
answer $K 1 '' 1
sh "$S/merge-when-green.sh" o/r 9 $H --merge prefix > "$T/out"
check "merge-when-green stops when it can't read the PR" '[ $? -eq 1 ] && ! has "$STUB/gh.log" "pr merge"'

### after-merge.sh
P=gh-pr-view-state,mergeCommit,mergedAt,baseRefName
R=gh-run-list-status,conclusion,name
project am
fresh closed
answer $P 1 'CLOSED - - main'
(cd "$T/am" && sh "$S/after-merge.sh" o/r 5) > "$T/out"
check "after-merge stops on a PR closed unmerged" '[ $? -eq 1 ] && has "$T/out" "closed without merging"'

fresh merged
M=$(upstream am docs.md text)
answer $P 1 'OPEN - - main'
answer $P 2 "MERGED $M 2026-12-14T10:00:05Z main"
answer $R 1 ''
answer $R 2 'pending ci'
answer $R 3 'success ci
skipped docs'
answer fid-sql 1 '[{"decided_at":"2026-12-14T10:00:01Z"}]'
(cd "$T/am" && sh "$S/after-merge.sh" --fid TASK-1 o/r 5) > "$T/out"
check "after-merge waits for the merge and CI, then fast-forwards" \
  '[ $? -eq 0 ] && [ "$(git -C "$T/am" rev-parse HEAD)" = "$M" ] && has "$T/out" "CI passed" && has "$STUB/gh.log" "run list --repo o/r --commit $M"'
check "after-merge --fid confirms the approval came first" 'has "$T/out" "came before the merge" && has "$STUB/fid.log" "subject_id = .TASK-1."'

fresh late
M=$(upstream am docs.md more)
answer $P 1 "MERGED $M 2026-12-14T11:00:00Z main"
answer $R 1 'success ci'
answer fid-sql 1 '[{"decided_at":"2026-12-14T11:00:07Z"}]'
(cd "$T/am" && sh "$S/after-merge.sh" --fid TASK-1 o/r 6) > "$T/out"
check "after-merge --fid flags an approval after the merge" '[ $? -eq 0 ] && has "$T/out" "APPROVAL AFTER MERGE"'
fresh missing
M=$(upstream am docs.md again)
answer $P 1 "MERGED $M 2026-12-14T11:30:00Z main"
answer $R 1 'success ci'
answer fid-sql 1 '[]'
(cd "$T/am" && sh "$S/after-merge.sh" --fid TASK-1 o/r 6) > "$T/out"
check "after-merge --fid flags a missing approval" 'has "$T/out" "NO APPROVAL"'

fresh red
M=$(upstream am docs.md red)
answer $P 1 "MERGED $M 2026-12-14T12:00:00Z main"
answer $R 1 'success lint
failure tests'
was=$(git -C "$T/am" rev-parse HEAD)
(cd "$T/am" && sh "$S/after-merge.sh" o/r 7) > "$T/out"
check "after-merge stops on failed CI, before the fast-forward" \
  '[ $? -eq 1 ] && has "$T/out" "failure tests" && [ "$(git -C "$T/am" rev-parse HEAD)" = "$was" ]'

fresh noci
answer $P 1 "MERGED $M 2026-12-14T12:00:00Z main"
answer $R 1 ''
(cd "$T/am" && ORCH_WAIT=3 sh "$S/after-merge.sh" o/r 7) > "$T/out"
check "after-merge stops when no CI runs" '[ $? -eq 1 ] && has "$T/out" "no CI runs"'

fresh dirty
answer $P 1 "MERGED $M 2026-12-14T12:00:00Z main"
answer $R 1 'success ci'
echo local > "$T/am/untracked"
(cd "$T/am" && sh "$S/after-merge.sh" o/r 7) > "$T/out"
check "after-merge leaves a checkout with changes alone" \
  '[ $? -eq 0 ] && [ "$(git -C "$T/am" rev-parse HEAD)" = "$was" ] && has "$T/out" "not fast-forwarded"'
rm "$T/am/untracked"

fresh loopchange
M=$(upstream am loops/loop.py 'print("new loop")')
answer $P 1 "MERGED $M 2026-12-14T13:00:00Z main"
answer $R 1 'success ci'
(cd "$T/am" && sh "$S/after-merge.sh" --loop wt EPIC-1 o/r 8) > "$T/out"
check "after-merge stops before the fast-forward when loops/ changed" \
  '[ $? -eq 1 ] && has "$T/out" "changed loops/" && [ "$(git -C "$T/am" rev-parse HEAD)" = "$was" ] && [ ! -d "$T/am/wt" ]'
git -C "$T/am" merge -q --ff-only origin/main

fresh restart
M=$(upstream am docs.md restart)
answer $P 1 "MERGED $M 2026-12-14T14:00:00Z main"
answer $R 1 'success ci'
(cd "$T/am" && LOOP_GH_REPO=o/r sh "$S/after-merge.sh" --loop wt EPIC-1 o/r 9) > "$T/out"
check "after-merge --loop restarts the loop after the fast-forward" \
  '[ $? -eq 0 ] && [ "$(git -C "$T/am" rev-parse HEAD)" = "$M" ] && has "$T/out" "new loop" && [ -d "$T/am/wt" ]'

### fid-loop.sh
project fl
cat > "$T/fl/loops/loop.py" << 'EOF'
import os
print("cwd", os.getcwd())
print("epic", os.environ["LOOP_EPIC"], "repo", os.environ["LOOP_GH_REPO"], "backlog", os.environ.get("LOOP_BACKLOG_EPIC"))
raise SystemExit(3)
EOF
git -C "$T/fl" commit -qam loop && git -C "$T/fl" push -q origin main
fresh waits
answer fid-sql 1 '[]'
answer fid-sql 3 '[{"decided_at":"2026-12-14T09:00:00Z"}]'
answer gh-repo-view-nameWithOwner 1 owner/proj
(cd "$T/fl" && LOOP_BACKLOG_EPIC=B-1 sh "$S/fid-loop.sh" --when-approved .orchestration/wt/loop E-1) > "$T/out"
rc=$?
check "fid-loop waits for the epic's approval" '[ "$(cat "$STUB/fid-sql.count")" -eq 3 ] && has "$STUB/fid.log" "approve-epic" && has "$T/out" "approved at 2026-12-14T09:00:00Z"'
check "fid-loop runs the loop in its worktree with its settings" \
  '[ $rc -eq 3 ] && has "$T/out" "cwd $T/fl/.orchestration/wt/loop" && has "$T/out" "epic E-1 repo owner/proj backlog B-1"'
check "fid-loop logs under .orchestration/out" 'ls "$T/fl/.orchestration/out/" | grep -q "^loop-E-1-"'
fresh never
answer fid-sql 1 '[]'
(cd "$T/fl" && ORCH_WAIT=2 sh "$S/fid-loop.sh" --when-approved wt2 E-2) > "$T/out"
check "fid-loop gives up when approval never comes" '[ $? -eq 1 ] && [ ! -d "$T/fl/wt2" ]'
(cd "$T/fl" && sh "$S/fid-loop.sh" wt3 "E-1;drop") > "$T/out" 2>&1
check "fid-loop refuses an epic ID that isn't one" '[ $? -eq 2 ]'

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
(cd "$T/fc" && sh "$S/fid-copy.sh" "$T/copy" sh -c 'cat .git/fid/journal/*.jsonl; echo "config=$XDG_CONFIG_HOME cache=$XDG_CACHE_HOME"; gh pr list; echo "gh exit $?"') > "$T/out" 2>&1
check "fid-copy copies the ledger and runs the command there" 'has "$T/out" "{\"event\":1}"'
check "fid-copy isolates fid's config and cache" 'has "$T/out" "config=$T/copy/config cache=$T/copy/cache"'
check "fid-copy disables gh" 'has "$T/out" "gh is disabled" && has "$T/out" "gh exit 1"'
check "fid-copy disables pushes" '! git -C "$T/copy/repo" push -q origin main 2> /dev/null'
check "fid-copy leaves the live ledger alone" '[ "$(cat "$L/fid.sqlite")" = db ] && [ -z "$(git -C "$T/fc" status --porcelain)" ]'
mkdir "$T/other" && echo x > "$T/other/x"
(cd "$T/fc" && sh "$S/fid-copy.sh" "$T/other") > "$T/out"
check "fid-copy refuses a directory that holds something else" '[ $? -eq 1 ]'

### Usage lines
for f in "$S"/*.sh; do
  sh "$f" > "$T/out" 2>&1
  check "$(basename "$f") prints its usage line without arguments" '[ $? -eq 2 ] && head -n 1 "$T/out" | grep -q "^Usage: $(basename "$f") "'
done

echo "$pass passed, $fail failed"
[ "$fail" -eq 0 ]
