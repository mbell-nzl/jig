#!/bin/sh
# Usage: ci-state.sh <checks|runs> [required-check...]
#
# Classifies raw gh fields on stdin. Checks: type, status, conclusion,
# context state, name. Runs: status, conclusion, optional name.
# Each required check must appear with SUCCESS; skipped does not satisfy it.
# Exit: 0 passed, 1 no success yet, 2 pending, 3 failed or unknown.
set -uf
usage() { awk 'NR > 1 && /^#/ { sub(/^# ?/, ""); print; next } NR > 1 { exit }' "$0" >&2; exit 2; }
[ $# -ge 1 ] || usage
kind=$1
shift
case $kind in checks | runs) ;; *) usage ;; esac
success=0 pending=0 failed=0
passed='
'
while IFS= read -r line; do
  [ -n "$line" ] || continue
  # Field extraction uses '-' for missing values; names may contain spaces.
  read -r type status conclusion state name <<EOF
$line
EOF
  if [ "$kind" = checks ]; then
    case $type in
      StatusContext) ;; # Its raw state is the fourth field.
      CheckRun)
        case $status in
          COMPLETED) state=$conclusion ;;
          QUEUED | IN_PROGRESS | PENDING | REQUESTED | WAITING | EXPECTED) state=PENDING ;;
          *) state=UNKNOWN ;;
        esac ;;
      *) state=UNKNOWN ;;
    esac
  else
    case $type in
      completed)
        case $status in
          success) state=SUCCESS ;;
          neutral) state=NEUTRAL ;;
          skipped) state=SKIPPED ;;
          *) state=UNKNOWN ;;
        esac ;;
      queued | in_progress | pending | requested | waiting) state=PENDING ;;
      *) state=UNKNOWN ;;
    esac
  fi
  case $state in
    SUCCESS) success=$((success + 1)); passed="$passed$name
" ;;
    PENDING | EXPECTED) pending=$((pending + 1)) ;;
    NEUTRAL | SKIPPED) ;;
    *) printf '%s\n' "$line"; failed=$((failed + 1)) ;;
  esac
done
[ "$failed" -eq 0 ] || exit 3
[ "$pending" -eq 0 ] || exit 2
for required in "$@"; do
  printf '%s' "$passed" | grep -Fx -- "$required" > /dev/null || exit 1
done
[ "$success" -gt 0 ] || exit 1
