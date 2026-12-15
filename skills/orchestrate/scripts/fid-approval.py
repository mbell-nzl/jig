"""Usage: python3 fid-approval.py <approval|epic_approval> <issue-id>

Read fid show --json from stdin; print the approval's state and timestamp.
"""
import json
import sys

if len(sys.argv) != 3 or sys.argv[1] not in ("approval", "epic_approval"):
    print(__doc__, file=sys.stderr)
    sys.exit(2)
field, issue_id = sys.argv[1:]
result = json.load(sys.stdin)["result"]
if result["issue"]["id"] != issue_id:
    sys.exit("fid show returned a different issue")
approval = result.get(field) or {}
state = approval.get("state", "missing")
at = approval.get("at", "-")
if state == "current" and (not isinstance(at, str) or not at or at == "-"):
    sys.exit("current approval has no timestamp")
print(state, at)
