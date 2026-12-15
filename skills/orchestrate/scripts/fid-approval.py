"""Read a current fid show approval, never a historical decision."""
import json
import sys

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
