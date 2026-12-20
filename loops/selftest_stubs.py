"""Small process stubs for the loop self-test; no test framework at startup."""
import json
import os
from pathlib import Path
import subprocess
import sys

ANSWER_SCENARIOS = ("answers-missing", "answers-invalid", "answer-refused", "answer-wrong-operation", "answer-missing-field", "answer-before-check", "answer-other-actor")
DISPOSITION_SCENARIOS = ("review-mixed", "review-closed", "review-open", "review-empty", "review-omitted", "review-unknown")
HEARTBEAT_SCENARIOS = ("heartbeat", "slow-heartbeat", "initial-heartbeat")
JUDGE_SCENARIOS = ("judge", "judge-pr-failure", "judge-pr-invalid",
                   "judge-swap-task", "judge-swap-handoff", "judge-swap-none", "judge-held",
                   "judge-wrong-actor", "judge-wrong-model", "judge-missing-actor", "judge-missing-model", "judge-missing-attribution")
REVIEW_SCENARIOS = ("review-streams", "review-held-primary", "review-held-separate",
                    "review-swap-task", "review-swap-handoff", "review-swap-stream", "review-swap-to-primary", "review-swap-none",
                    "review-wrong-primary-actor", "review-wrong-primary-model", "review-wrong-separate-actor", "review-wrong-separate-model",
                    "review-missing-primary-actor", "review-missing-primary-model", "review-missing-primary-attribution",
                    "review-missing-separate-actor", "review-missing-separate-model", "review-missing-separate-attribution")
READY_TASKS = {
    "FID-in-merge": ("merge", "FID-epic", True),
    "FID-in-approval": ("approval", "FID-epic", True),
    "FID-out-merge": ("merge", "FID-other", True),
    "FID-out-approval": ("approval", "FID-other", True),
    "FID-no-epic": ("merge", None, True),
    "FID-reviewed": ("review", "FID-epic", True),
    "FID-already-ready": ("merge", "FID-epic", False),
}
JUDGE_PR = {
    "url": "https://github.com/test/project/pull/17", "title": "Judge PR fixture",
    "body": "PR body with `evidence`\nSecond line.",
    "comments": [{"author": {"login": "mark"}, "body": "PR comment: check the evidence."}],
    "reviews": [{"author": {"login": "reviewer"}, "body": "PR review: verified.", "state": "APPROVED"}],
    "headRefName": "test-task", "headRefOid": "a" * 40,
    "baseRefName": "main", "baseRefOid": "b" * 40,
}


def reviewer_input(scenario):
    dispositions = [{"finding_id": finding_id, "disposition": disposition, "reason": "Verified `" + finding_id + "`."}
                    for finding_id, disposition in (("RND-123abc-1", "resolved"),
                                                    ("RND-123abc-2", "not-applicable"),
                                                    ("RND-123abc-3", "open"),
                                                    ("RND-123abc-4", "resolved"),
                                                    ("RND-123abc-5", "not-applicable"),
                                                    ("RND-123abc-6", "open"))]
    selected = {"review-mixed": dispositions, "review-closed": dispositions[:3],
                "review-open": dispositions[3:], "review-empty": [], "review-omitted": [],
                "review-unknown": [{"finding_id": "RND-ffffff-1", "disposition": "resolved", "reason": "Unknown finding."}]}
    result = {"reviewer": {"actor": "agent:sol-reviewer", "model": "openai/gpt-6.1-sol", "session_id": "test"},
              "stream": "primary", "profiles": ["code"], "verdict": "APPROVE", "purpose": "Test dispositions",
              "verification": "Focused tests passed.", "findings": [
                  {"profile": "code", "severity": "minor", "summary": "New finding", "location": None,
                   "evidence": "New evidence", "fix": "New fix"}]}
    if scenario != "review-omitted":
        result["dispositions"] = selected[scenario]
    return result


def log_event(root, name):
    with (root / "calls").open("a") as log:
        log.write(json.dumps([name, str(Path.cwd()), []]) + "\n")


def stub(name):
    root = Path(os.environ["STUB_ROOT"])
    scenario = os.environ["STUB_SCENARIO"]
    args = sys.argv[2:]
    with (root / "calls").open("a") as log:
        log.write(json.dumps([name, str(Path.cwd()), args]) + "\n")
    if name == "agent":
        if args == ["--version"]:
            if os.getenv("STUB_VERSION_FAILURE") == "1":
                sys.exit(2)
            print("codex-cli 0.172.0")
            return
        assert os.environ["LOOP_FID"], "agent needs the loop's fid executable"
        context = json.loads(Path(os.environ["LOOP_CONTEXT"]).read_text()) if scenario in REVIEW_SCENARIOS else None
        stream = context["work"]["review"]["stream"] if context else None
        usage_format = os.getenv("LOOP_SEPARATE_REVIEWER_USAGE", os.environ["LOOP_REVIEWER_USAGE"]) if stream == "separate" else os.environ["LOOP_REVIEWER_USAGE"]
        print(json.dumps({"type": "result", "usage": {"input_tokens": 10, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0, "output_tokens": 2}}) if context and usage_format == "claude" else
              json.dumps({"type":"turn.completed","usage":{"input_tokens":10,"cached_input_tokens":0,"cache_write_input_tokens":0,"output_tokens":2,"reasoning_output_tokens":0}}), flush=True)
        print("stderr diagnostic", file=sys.stderr)
        if (root / "stub-review.json").exists():
            review_path = Path(os.environ["LOOP_REVIEW"])
            review_path.write_bytes((root / "stub-review.json").read_bytes())
            input_path = review_path.with_name("review-input.json")
            if os.getenv("STUB_REVIEW_INPUT_LINK") == "hard":
                os.link(review_path, input_path)
            elif os.getenv("STUB_REVIEW_INPUT_LINK") == "symlink":
                input_path.symlink_to(review_path.name)
            (root / "review-output").touch()
            return
        if context:
            reviewer = {"actor": os.environ["LOOP_ACTOR"], "model": os.environ["LOOP_MODEL"], "session_id": os.environ["LOOP_SESSION"]}
            prompt = sys.stdin.read()
            assert "You are the jig reviewer." in prompt
            assert json.dumps(context) in prompt
            with (root / "calls").open("a") as log:
                log.write(json.dumps(["review-launch", str(Path.cwd()), {**reviewer, "hold": os.environ["LOOP_HOLD"], "stream": stream, "args": args}]) + "\n")
            if scenario.startswith("review-wrong-" + stream + "-"):
                field = scenario.rsplit("-", 1)[1]
                prefix = "LOOP_REVIEWER" if stream == "separate" else "LOOP_SEPARATE_REVIEWER"
                reviewer[field] = os.environ[prefix + "_" + field.upper()]
            if scenario.startswith("review-missing-" + stream + "-"):
                field = scenario.rsplit("-", 1)[1]
                for missing in ("actor", "model") if field == "attribution" else (field,):
                    del reviewer[missing]
            review = {"reviewer": reviewer, "stream": stream, "profiles": ["code"], "verdict": "APPROVE",
                      "purpose": "Review streams", "verification": "Stub review", "findings": []}
            with (root / "calls").open("a") as log:
                log.write(json.dumps(["agent-review", str(Path.cwd()), review]) + "\n")
            Path(os.environ["LOOP_REVIEW"]).write_text(json.dumps(review))
            return
        if scenario in JUDGE_SCENARIOS:
            context=json.loads(Path(os.environ["LOOP_CONTEXT"]).read_text())
            assert os.environ["LOOP_ACTOR"]=="agent:sol-judge"
            assert context["receipts"]["issue"]["id"]=="FID-123abc"
            assert context["pr"] == {**JUDGE_PR, "headRefOid": context["work"]["review"]["handoff"]["head"]}
            assert json.dumps(context) in sys.stdin.read(), "judge needs the PR snapshot in its prompt too"
            assert "judge sentinel" not in Path(os.environ["LOOP_CONTEXT"]).read_text()
            reviewer = {"actor": os.environ["LOOP_ACTOR"], "model": os.environ["LOOP_MODEL"], "session_id": os.environ["LOOP_SESSION"], "effort": "xhigh"}
            if scenario.startswith("judge-wrong-"):
                field = scenario.rsplit("-", 1)[1]
                reviewer[field] = "agent:wrong-judge" if field == "actor" else "openai/wrong-model"
            if scenario.startswith("judge-missing-"):
                field = scenario.rsplit("-", 1)[1]
                for missing in ("actor", "model") if field == "attribution" else (field,):
                    del reviewer[missing]
            review = {"reviewer": reviewer, "stream": "judge", "profiles": ["merge"], "verdict": "HOLD",
                      "reason": "Required merge evidence is incomplete.", "purpose": "Judge the hand-off's readiness to merge.",
                      "verification": "Stub PR and receipt inspection.", "findings": [],
                      "lane_raise": {"lane": "assured", "reason": "The change needs an independent review."}}
            with (root / "calls").open("a") as log:
                log.write(json.dumps(["agent-review", str(Path.cwd()), review]) + "\n")
            Path(os.environ["LOOP_REVIEW"]).write_text(json.dumps(review))
            return
        if scenario in DISPOSITION_SCENARIOS:
            Path(os.environ["LOOP_REVIEW"]).write_text(json.dumps(reviewer_input(scenario)))
            (root / "review-output").touch()
            return
        if scenario in HEARTBEAT_SCENARIOS:
            log_event(root, "agent-ready")
            (root / "agent-ready").write_text("ready")
            # A failed renewal must kill an agent that is still waiting. A
            # successful slow renewal explicitly releases it to fail instead.
            (root / "renewing").read_text()
            log_event(root, "agent-exiting")
            # Leave this FIFO descriptor open until process exit. The renewal
            # reads EOF only once the agent really exited, independent of load.
            os.open(root / "agent-exit", os.O_WRONLY)
            os._exit(42)
        Path(os.environ["LOOP_REPORT"]).write_text("## Left over\n- Follow-up task\n" if scenario == "leftovers" else "Report\n")
        if scenario in ANSWER_SCENARIOS and scenario != "answers-missing":
            Path(os.environ["LOOP_ANSWERS"]).write_text("{bad-json" if scenario == "answers-invalid" else
                json.dumps([{"finding_id": "RND-123abc-1", "answer": "Fixed in `abc123`."}]))
        log_event(root, "agent-completed")
        return
    if name == "gh":
        if scenario.startswith("ready-"):
            task = args[2].rsplit("/", 1)[1]
            marker = root / ("ready-" + task)
            if args[:2] == ["pr", "view"]:
                print(json.dumps({"isDraft": READY_TASKS[task][2] and not marker.exists()}))
            elif args[:2] == ["pr", "ready"]:
                assert READY_TASKS[task][2] and not marker.exists(), "PR is already ready"
                marker.touch()
            else:
                raise AssertionError(args)
            return
        if scenario in JUDGE_SCENARIOS:
            assert args[:6] == ["pr", "view", JUDGE_PR["url"], "--repo", "test/project", "--json"], args
            assert set(args[6].split(",")) == set(JUDGE_PR), args
            if scenario == "judge-pr-failure":
                print("PR snapshot unavailable", file=sys.stderr)
                sys.exit(1)
            if scenario == "judge-pr-invalid":
                print("{bad-json")
                return
            head = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
            print(json.dumps({**JUDGE_PR, "headRefOid": head}))
            return
        print("https://github.com/test/project/pull/1")
        return
    assert args.pop(0) == "--json", args
    command = args[0]
    operation = {"next": "next.claim" if "--claim" in args else "next.get",
                 "done": "task.done", "start": "task.start", "epic":"epic.validation.verify",
                 "heartbeat": "hold.heartbeat", "park": "hold.park",
                 "show": "issue.show", "status": "project.status", "backup": "project.backup",
                 "review": "review." + (args[1] if command == "review" else ""), "usage": "usage.record", "finding": "finding." + (args[1] if command == "finding" else ""), "check": "check.execute"}[command]
    result = {}
    if command == "next":
        kind = "new" if scenario in ("heartbeat", "missing-nested", "slow-heartbeat", "claim-no-hold", "work-no-task", "park-failure", "backup-failure", "initial-heartbeat", "leftovers") else "none"
        if scenario in ANSWER_SCENARIOS and Path.cwd().name == "build":
            kind = "rework"
        if scenario in JUDGE_SCENARIOS and Path.cwd().name != "build" and not (root / "judged").exists():
            kind="judge"
            if scenario == "judge-held" and args[args.index("--actor") + 1] != json.loads((root / "RCL-held").read_text())["actor"]:
                kind = "none"
        if scenario in DISPOSITION_SCENARIOS and Path.cwd().name != "build" and not (root / "reviewed").exists():
            kind = "review"
        if scenario in REVIEW_SCENARIOS and Path.cwd().name != "build":
            stream = "separate" if scenario in ("review-held-separate", "review-swap-to-primary") or scenario.startswith(("review-wrong-separate-", "review-missing-separate-")) or (root / "recorded-primary").exists() else "primary"
            kind = "none" if (root / "recorded-separate").exists() else "review"
            if scenario == "review-held-" + stream and not (root / ("recorded-" + stream)).exists():
                held = json.loads((root / "RCL-held").read_text())
                if args[args.index("--actor") + 1] != held["actor"]: kind = "none"
        if scenario == "role-change":
            kind = "new" if "--claim" in args or Path.cwd().name == "build" else "review"
        if scenario in ("review-swap-none", "judge-swap-none") and "--claim" in args:
            kind = "none"
        result = {"kind": kind, "task": {"id": "FID-123abc"} if kind in ("new", "rework") else None,
                  "hold": {"id": "HLD-123abc"} if kind in ("new", "rework") and "--claim" in args else None,
                  "waiting": {"kind": "waiting-for-you"} if kind == "none" else None, "answer": None}
        if kind in ("review", "judge"):
            result["task"] = {"id": "FID-123abc"}
            result["review"] = {"handoff": {"id": "HOF-123abc", "head": "unused", "base": "unused", "pr": "unused"},
                                "stream": "judge" if kind=="judge" else "primary", "required_profiles": ["merge"] if kind=="judge" else ["code"]}
            if scenario in REVIEW_SCENARIOS:
                result["review"]["stream"] = stream
                if "--claim" in args:
                    result["hold"] = {"id": "RCL-held" if scenario == "review-held-" + stream else "RCL-" + stream}
                    if scenario == "review-swap-task": result["task"]["id"] = "FID-other"
                    if scenario == "review-swap-handoff": result["review"]["handoff"]["id"] = "HOF-other"
                    if scenario == "review-swap-stream": result["review"]["stream"] = "separate"
                    if scenario == "review-swap-to-primary": result["review"]["stream"] = "primary"
                    claim = {"actor": args[args.index("--actor") + 1], "model": args[args.index("--model") + 1],
                             "stream": result["review"]["stream"], "hold": result["hold"]["id"]}
                    claim_path = root / result["hold"]["id"]
                    if claim_path.exists():
                        stored = json.loads(claim_path.read_text())
                        assert all(stored[key] == claim[key] for key in ("actor", "stream", "hold")), "reuse the existing hold unchanged"
                        claim = stored
                    else:
                        claim_path.write_text(json.dumps(claim))
                    result["hold"]["model"] = claim["model"]
            if kind=="judge" or scenario in DISPOSITION_SCENARIOS or scenario in REVIEW_SCENARIOS:
                result["review"]["handoff"]["head"]=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
                result["review"]["handoff"]["pr"]=JUDGE_PR["url"]
                if "--claim" in args and scenario not in REVIEW_SCENARIOS:
                    result["hold"] = {"id": "RCL-123abc"}
            if kind == "judge" and "--claim" in args:
                if scenario == "judge-held":
                    held = json.loads((root / "RCL-held").read_text())
                    result["hold"] = {"id": held["hold"], "model": held["model"]}
                if scenario == "judge-swap-task": result["task"]["id"] = "FID-other"
                if scenario == "judge-swap-handoff": result["review"]["handoff"]["id"] = "HOF-other"
        if scenario.startswith("review-held-") and kind == "none" and not (root / "recorded-separate").exists():
            result["waiting"] = {"kind": "review", "task_id": "FID-123abc"}
        if scenario in ("review-swap-none", "judge-swap-none") and "--claim" in args:
            result["waiting"] = {"kind": "review"}
        if scenario == "none-task":
            result["task"] = {"id": "FID-123abc"}
        if scenario == "none-hold":
            result["hold"] = {"id": "HLD-123abc"}
        if scenario == "work-no-task":
            result["task"] = None
        if scenario == "claim-no-hold" and "--claim" in args:
            result["hold"] = None
        if scenario == "unknown":
            result["kind"] = "future-work"
        if scenario == "unknown-wait":
            result["waiting"] = {"kind": "future-wait"}
        if scenario == "missing":
            del result["answer"]
        if scenario == "missing-nested":
            result["task"] = {}
        if "--claim" in args:
            with (root / "calls").open("a") as log:
                log.write(json.dumps(["claim-reply", str(Path.cwd()), result]) + "\n")
    if command == "done":
        result = {"outcomes": [{"task_id": "FID-123abc", "status": "waiting", "refusal": {"code": "done-not-merged"}},
                               {"task_id": "FID-456abc", "status": "completed", "completion": {"task_id": "FID-456abc"}},
                               {"task_id": "FID-789abc", "status": "refused", "refusal": {"code": "done-open-major"}},
                               {"task_id": "FID-abcdef", "status": "github-unavailable", "refusal": {"code": "github-unavailable"}}]}
        if scenario == "unknown-done":
            result["outcomes"][0]["status"] = "future-outcome"
    if command == "show":
        result = {"issue": {"id": "FID-123abc", "parent_id": None, "title": "Test task", "spec_md_path": None, "acceptance_criteria": []}, "handoff": None,
                  "checks": [{"name": "test", "required": True, "satisfied": scenario == "leftovers"}]}
        if scenario.startswith("ready-"):
            task = args[1]
            result["issue"].update(id=task, parent_id=READY_TASKS[task][1])
            result["handoff"] = {"pr": "https://github.com/test/project/pull/" + task}
    if command == "status":
        result = {"needs_you": []}
        if scenario == "epic-verify":
            result["needs_you"] = [{"kind":"epic-validation-verify","subject":{"type":"epic","id":epic}} for epic in ("FID-epic","FID-epic","FID-other")]
        if scenario.startswith("ready-"):
            result["needs_you"] = [{"kind": kind, "subject": {"type": "task", "id": task}}
                                   for task, (kind, _, _) in READY_TASKS.items()]
    if command == "epic":
        result = {"epic_id":args[3],"checks":[{"id":"EVR-123abc","validation_id":"V1","outcome":"failed","commit":"a"*40}]}
    if command == "review":
        result = {"task_id": "FID-123abc", "rounds": []}
        if scenario in DISPOSITION_SCENARIOS:
            # These findings close after context is read, while the reviewer runs.
            findings = [{"id": f"RND-123abc-{i}", "profile": "code", "severity": "minor", "summary": "Earlier finding",
                         "location": None, "evidence": "Evidence", "fix": "Fix", "open": i > 3 or not (root / "review-output").exists()}
                        for i in range(1, 7)]
            result["rounds"] = [{"id": "RND-123abc", "handoff_id": "HOF-123abc", "stream": "primary", "profiles": ["code"],
                                 "verdict": "APPROVE", "current": False, "findings": findings}]
        if scenario in ANSWER_SCENARIOS:
            finding = {"id": "RND-123abc-1", "profile": "code", "severity": "major", "summary": "Retry", "location": None,
                       "evidence": "Missing retry", "fix": "Cover retry", "open": True}
            if scenario == "answer-other-actor":
                finding["responses"] = [{"actor": "human:mark", "text": "Please fix this."}]
            result["rounds"] = [{"id": "RND-123abc", "handoff_id": "HOF-123abc", "stream": "primary", "profiles": ["code"],
                                 "verdict": "CHANGES", "current": True, "findings": [finding]}]
        if args[1]=="record":
            assert scenario in JUDGE_SCENARIOS or scenario in DISPOSITION_SCENARIOS or scenario in REVIEW_SCENARIOS
            payload = Path(args[args.index("--input") + 1]).read_bytes()
            if len(payload) > 1_048_576:
                print(json.dumps({"contract_version": "fid-cli.v2", "ok": False, "operation": operation,
                                  "error": {"code": "invalid-argument", "retryable": False}}), file=sys.stderr)
                sys.exit(2)
            review_input = json.loads(payload)
            with (root / "calls").open("a") as log:
                log.write(json.dumps(["review-input", str(Path.cwd()), review_input]) + "\n")
            if review_input["stream"] == "judge":
                assert review_input["profiles"] == ["merge"] and review_input["verdict"] in ("MERGE", "HOLD")
                assert review_input["findings"] == [] and not review_input.get("dispositions")
                assert all(review_input[field].strip() for field in ("reason", "purpose", "verification"))
            if scenario in REVIEW_SCENARIOS:
                assert args[args.index("--actor") + 1] == review_input["reviewer"]["actor"]
                (root / ("recorded-" + review_input["stream"])).touch()
            if scenario in DISPOSITION_SCENARIOS:
                known = {f["id"]: f for f in findings}
                if any(d["finding_id"] not in known or not known[d["finding_id"]]["open"] for d in review_input.get("dispositions", [])):
                    print(json.dumps({"contract_version": "fid-cli.v2", "ok": False, "operation": operation,
                                      "error": {"code": "invalid-argument", "retryable": False}}), file=sys.stderr)
                    sys.exit(2)
            (root / ("judged" if review_input["stream"] == "judge" else "reviewed")).touch()
            result={"round":{"id":"RND-456def","task_id":"FID-123abc","handoff_id":"HOF-123abc","stream":review_input["stream"],"profiles":["merge"] if review_input["stream"]=="judge" else ["code"],"verdict":"","findings":[],"sealed":True}}
    if command == "finding":
        result = {"response": {"id": "FRS-123abc", "finding_id": "RND-123abc-1", "task_id": "FID-123abc", "handoff_id": "HOF-123abc",
                               "actor": "agent:sol-builder", "text": "Fixed in `abc123`.", "at": "2026-11-28T00:00:00Z"}}
        if scenario == "answer-wrong-operation":
            operation = "finding.defer"
        if scenario == "answer-missing-field":
            del result["response"]["text"]
    if command == "check" or command == "finding" and scenario == "answer-refused":
        print(json.dumps({"contract_version": "fid-cli.v2", "ok": False, "operation": operation,
                          "error": {"code": "check-probe-stopped" if command == "check" else "invalid-argument", "retryable": False}}), file=sys.stderr)
        sys.exit(4)
    if command == "usage":
        if os.getenv("STUB_USAGE_FAILURE") == "1":
            print(json.dumps({"contract_version":"fid-cli.v2", "operation":operation, "ok":False, "error":{"code":"invalid-argument", "retryable":False}}), file=sys.stderr)
            sys.exit(2)
        stdout = Path(args[args.index("--tool-output") + 1]).read_text()
        assert "stderr diagnostic" not in stdout
        parsed = json.loads(stdout)
        if scenario in REVIEW_SCENARIOS and args[args.index("--tool") + 1] == "claude":
            assert parsed["type"] == "result"
            assert parsed["usage"] == {"input_tokens": 10, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0, "output_tokens": 2}
        else:
            assert parsed["type"] == "turn.completed"
        if scenario in REVIEW_SCENARIOS:
            claim = json.loads((root / args[args.index("--hold") + 1]).read_text())
            assert claim["actor"] == args[args.index("--actor") + 1]
            with (root / "calls").open("a") as log:
                log.write(json.dumps(["review-usage", str(Path.cwd()), {**claim, "format": args[args.index("--tool") + 1]}]) + "\n")
        if os.getenv("STUB_VERSION_FAILURE") != "1":
            assert args[args.index("--tool-version") + 1] == "codex-cli 0.172.0"
        result = {"usage": {"id":"USG-123abc", "task_id":"FID-123abc", "hold_id":"HLD-123abc", "actor":"agent:sol-builder", "model":"openai/sol", "role":"build", "stream":"", "format":"codex", "counts":{"uncached_input":10,"cache_read":0,"cache_write":0,"output":2,"reasoning":0,"total":12}, "models":{}, "reported":[], "input_digest":"sha256:"+"a"*64, "parser_revision":"codex/1", "tool_version":"codex-cli 0.172.0", "version_source":"caller", "recorded_at":"2026-11-25T00:00:00Z"}}
        if scenario in REVIEW_SCENARIOS:
            result["usage"].update(actor=claim["actor"], model=claim["model"], stream=claim["stream"], role="review",
                                   hold_id=claim["hold"], format=args[args.index("--tool") + 1])
    if command == "start":
        result = {"task_id": "FID-123abc", "hold_id": "HLD-123abc", "status": "in_progress"}
    if command == "park":
        result = {"task_id": "FID-123abc", "hold_id": "HLD-123abc", "mode": "interrupted", "kept_for_worktree": True, "reason": "failure"}
    if command == "backup":
        result = {"backup": {"outcome": "pushed"}}
    if (scenario in ("park-failure", "backup-failure") and command == "heartbeat" or
            scenario == "park-failure" and command == "park" or
            scenario == "backup-failure" and command == "backup"):
        print(json.dumps({"contract_version": "fid-cli.v2", "ok": False, "operation": operation,
                          "error": {"code": command + "-probe-failed", "retryable": False}}), file=sys.stderr)
        sys.exit(4)
    if command == "heartbeat":
        count = root / ("heartbeats-" + args[args.index("--hold") + 1] if scenario in REVIEW_SCENARIOS else "heartbeats")
        renewed = root / "renewal-finished"
        if count.exists() and scenario in HEARTBEAT_SCENARIOS and not renewed.exists():
            (root / "agent-ready").read_text()
        if count.exists() and scenario == "slow-heartbeat" and not renewed.exists():
            log_event(root, "heartbeat-started")
            (root / "renewing").write_text("renewing")
            (root / "agent-exit").read_text()
            log_event(root, "heartbeat-finished")
            renewed.touch()
        elif count.exists() and scenario != "slow-heartbeat":
            log_event(root, "heartbeat-failed")
            print(json.dumps({"contract_version": "fid-cli.v2", "ok": False, "operation": operation,
                              "error": {"code": "hold-not-current", "retryable": False}}), file=sys.stderr)
            sys.exit(4)
        count.touch()
        result = {"task_id": "FID-123abc", "hold_id": "HLD-123abc", "last_heartbeat_at": "2026-11-25T00:00:00Z",
                  "expires_at": "2026-11-25T01:00:00Z", "heartbeat_interval_seconds": 300 if scenario in ANSWER_SCENARIOS or scenario in DISPOSITION_SCENARIOS or scenario in JUDGE_SCENARIOS or scenario in REVIEW_SCENARIOS or scenario == "leftovers" else 0.01}
    if command == "next" and scenario in ("empty", "malformed"):
        print("" if scenario == "empty" else "{bad-json")
        return
    if command == "next" and scenario == "wrong-operation" and "--claim" not in args:
        operation = "next.claim"
    if command == "done" and scenario == "empty-done":
        return
    if scenario == "nonzero":
        print(json.dumps({"contract_version": "fid-cli.v2", "ok": False, "operation": operation,
                          "error": {"code": "internal-error", "retryable": False}}), file=sys.stderr)
        sys.exit(7)
    if command == "next" and scenario == "result-null":
        result = None
    reply = {"contract_version": "fid-cli.future" if scenario == "version" else "fid-cli.v2",
             "ok": scenario != "false-ok", "operation": operation, "result": result}
    print(json.dumps(reply), file=sys.stderr if scenario == "nonzero-success" else sys.stdout)
    if scenario == "nonzero-success":
        sys.exit(7)


if __name__ == "__main__":
    stub(sys.argv[1])
