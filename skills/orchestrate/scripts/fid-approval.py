"""Usage: python3 fid-approval.py approval <issue-id> <owner/repo> <pr> <head> [<loop-epic>]
       python3 fid-approval.py epic_approval <issue-id>

Read fid show --json from stdin; print the approval's state and timestamp.
"""
import json
import sys

if not (len(sys.argv) == 3 and sys.argv[1] == "epic_approval"
        or len(sys.argv) in (6, 7) and sys.argv[1] == "approval"):
    print(__doc__, file=sys.stderr)
    sys.exit(2)
field, issue_id = sys.argv[1:3]
result = json.load(sys.stdin)["result"]
if result["issue"]["id"] != issue_id:
    sys.exit("fid show returned a different issue")
if field == "approval":
    repo, pr, head = sys.argv[3:6]
    handoff = result.get("handoff") or {}
    if handoff.get("pr") != f"https://github.com/{repo}/pull/{pr}" or handoff.get("head") != head:
        sys.exit("approval hand-off does not match the watched PR and head")
    if len(sys.argv) == 7 and sys.argv[6] and result["issue"].get("parent_id") != sys.argv[6]:
        sys.exit("task's parent does not match the requested loop epic")
approval = result.get(field) or {}
state = approval.get("state", "missing")
at = approval.get("at", "-")
if state == "current" and (not isinstance(at, str) or not at or at == "-"):
    sys.exit("current approval has no timestamp")
print(state, at)
