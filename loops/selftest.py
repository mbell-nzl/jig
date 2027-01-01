"""V9: exercise the process boundary with isolated git, fid, gh and agents."""
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest import mock
import contextlib
import io
import loop
from selftest_leftovers import LeftoversTest
from selftest_stubs import (ANSWER_SCENARIOS, DISPOSITION_SCENARIOS,
                            HEARTBEAT_SCENARIOS, JUDGE_PR, READY_TASKS, reviewer_input)

SOURCE = Path(__file__).resolve().parent
STUB_SOURCE = SOURCE / "selftest_stubs.py"


def isolated_env(root):
    return {**{k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "LOOP_", "STUB_"))},
            "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CEILING_DIRECTORIES": os.pathsep.join((str(root.parent), str(SOURCE.parent))),
            # Disable automatic background work before even the first git init.
            "GIT_CONFIG_COUNT": "2", "GIT_CONFIG_KEY_0": "maintenance.auto", "GIT_CONFIG_VALUE_0": "false",
            "GIT_CONFIG_KEY_1": "gc.auto", "GIT_CONFIG_VALUE_1": "0",
            "XDG_CONFIG_HOME": str(root / "config"), "XDG_CACHE_HOME": str(root / "cache")}


class Selftest(unittest.TestCase):
    def test_fixtures_ignore_callers_git_environment_and_config(self):
        with tempfile.TemporaryDirectory(prefix="jig-loop-caller-") as tmp:
            root = Path(tmp)
            caller = root / "caller"
            caller.mkdir()
            env = isolated_env(root)
            subprocess.run(["git", "init", "-q", "--template=", "-b", "main", str(caller)], env=env, check=True)
            (caller / "tracked").write_text("Keep the caller's work.\n")
            subprocess.run(["git", "-C", str(caller), "add", "tracked"], env=env, check=True)
            subprocess.run(["git", "-C", str(caller), "-c", "user.name=Mark", "-c", "user.email=",
                            "commit", "-qm", "caller"], env=env, check=True)
            home = root / "home"
            home.mkdir()
            config = "[commit]\n\tgpgsign = true\n[gpg]\n\tprogram = /nonexistent/jig-selftest-signing\n"
            (home / ".gitconfig").write_text(config)
            system = root / "system.gitconfig"
            system.write_text(config)
            for poison in (
                {"GIT_DIR": str(caller / ".git"), "GIT_WORK_TREE": str(caller),
                 "GIT_COMMON_DIR": str(caller / ".git"), "GIT_INDEX_FILE": str(caller / ".git/index"),
                 "GIT_OBJECT_DIRECTORY": str(caller / ".git/objects"), "GIT_CALLER_SENTINEL": "inherited"},
                {"HOME": str(home)},
                {"GIT_CONFIG_SYSTEM": str(system), "GIT_CONFIG_NOSYSTEM": "0"},
                {"GIT_CONFIG_COUNT": "2", "GIT_CONFIG_KEY_0": "commit.gpgsign", "GIT_CONFIG_VALUE_0": "true",
                 "GIT_CONFIG_KEY_1": "gpg.program", "GIT_CONFIG_VALUE_1": "/nonexistent/jig-selftest-signing"},
            ):
                with self.subTest(poison=poison):
                    baseline = {str(p.relative_to(caller)): p.read_bytes() for p in caller.rglob("*") if p.is_file()}
                    inherited = {**env, **poison}
                    if "HOME" in poison:
                        inherited.pop("GIT_CONFIG_GLOBAL")
                    result = subprocess.run([sys.executable, "-B", str(SOURCE / "selftest.py"),
                                             "Selftest.test_leftovers_without_backlog_stop_and_park_before_publishing",
                                             "Selftest.test_project_branch_and_pr_names",
                                             "Selftest.test_review_context_findings"],
                                            cwd=caller, env=inherited, capture_output=True, text=True)
                    after = {str(p.relative_to(caller)): p.read_bytes() for p in caller.rglob("*") if p.is_file()}
                    self.assertEqual(after, baseline, "fixtures wrote to the caller's repository")
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_repository_must_be_explicit_before_claiming_work(self):
        for repo in (None, "", " \t"):
            with self.subTest(repo=repo):
                result, calls = self.run_loop("none", settings={"LOOP_GH_REPO": repo})
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertIn("LOOP_GH_REPO must name the project's owner/repository", result.stderr)
                self.assertEqual(calls, [], "missing repository must fail before fid, gh or agents run")

    def test_project_branch_and_pr_names(self):
        tasks = [({"id": "FID-123abc", "spec_md_path": "docs/briefs/2.6.md", "title": "2.6 Usage capture"},
                  "2.6", "2.6-usage-capture"),
                 ({"id": "FID-123abc", "spec_md_path": None, "title": "Usage capture"},
                  "FID-123abc", "FID-123abc-usage-capture"),
                 ({"id": "FID-123abc", "spec_md_path": "docs/briefs/.gitignore.md", "title": ".gitignore Update rules"},
                  ".gitignore", "FID-123abc-update-rules")]
        with tempfile.TemporaryDirectory(prefix="jig-loop-names-") as tmp:
            root = Path(tmp)
            with mock.patch.dict(os.environ, isolated_env(root), clear=True):
                loop.run(root, "git", "init", "-q", "--template=", "-b", "main")
                def commit(subject):
                    loop.run(root, "git", "-c", "user.name=Mark", "-c", "user.email=",
                             "commit", "-qm", subject, "--allow-empty")
                commit("fixture")
                loop.run(root, "git", "update-ref", "refs/remotes/origin/main", "HEAD")
                loop.run(root, "git", "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")
                for task, stem, branch in tasks:
                    with self.subTest(branch=branch):
                        actual = loop.task_branch(task)
                        self.assertEqual(actual, branch)
                        loop.run(root, "git", "branch", actual)
                for subject, selected in (("fix: first change", "fix: first change"),
                                          ("feat(usage): capture", "feat(usage): capture"),
                                          ("feat: later change", "feat(usage): capture")):
                    commit(subject)
                    for task, stem, branch in tasks:
                        with self.subTest(subject=subject, stem=stem):
                            self.assertEqual(loop.pr_title(root, task), selected + " (" + stem + ")")

    def test_leftovers_without_backlog_stop_and_park_before_publishing(self):
        for epic in (None, "", " \t"):
            with self.subTest(epic=epic):
                result, calls = self.run_loop("leftovers", usage="none", settings={"LOOP_BACKLOG_EPIC": epic})
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertIn("LOOP_BACKLOG_EPIC must name the backlog epic for Left over tasks", result.stderr)
                commands = [c[2][1] for c in calls if c[0] == "fid"]
                self.assertIn("agent-completed", [c[0] for c in calls])
                self.assertNotIn("issue", commands)
                self.assertNotIn("handoff", commands)
                self.assertFalse(any(c[0] == "gh" for c in calls))
                self.assertEqual(commands[-2:], ["park", "backup"])

    def test_review_dispositions(self):
        for scenario in DISPOSITION_SCENARIOS:
            with self.subTest(scenario=scenario):
                selected = {"actor": "agent:astra-reviewer", "model": "openai/gpt-6.3-astra"}
                result, calls = self.run_loop(scenario, usage="none", settings={"LOOP_REVIEWER_" + key.upper(): value for key, value in selected.items()})
                expected = reviewer_input(scenario)
                self.assert_attribution_replacement(result, expected["reviewer"], selected)
                expected["reviewer"].update(selected)
                dropped = [d["finding_id"] for d in expected.get("dispositions", [])
                           if d["finding_id"] in ("RND-123abc-1", "RND-123abc-2", "RND-123abc-3")]
                if dropped:
                    expected["dispositions"] = [d for d in expected["dispositions"] if d["finding_id"] not in dropped]
                recorded = [c[2] for c in calls if c[0] == "review-input"]
                self.assertEqual(recorded, [expected], result.stderr)
                if scenario == "review-unknown":
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("invalid-argument", result.stderr)
                else:
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertIn("none:", result.stdout)
                self.assertEqual([line for line in result.stdout.splitlines() if line.startswith("dropped disposition")],
                                 [f"dropped disposition of closed finding: {finding_id}" for finding_id in dropped])

    def test_review_duplicate_fields_never_record(self):
        # Literal JSON is required: serialising a dict would erase duplicates.
        original = r'''{"reviewer":{"actor":"agent:sol-reviewer","model":"openai/gpt-6.1-sol","session_id":"test"},
"stream":"primary","profiles":["code"],"purpose":"Duplicate fields","verification":"Probe",
"verdict":"CHANGES","findings":[{"profile":"code","severity":"major","summary":"Blocking issue",
"location":null,"evidence":"Evidence","fix":"Fix"}]}'''
        cases = {
            "verdict-and-findings": original[:-1] + ',"verdict":"APPROVE","findings":[]}',
            "escaped-key": original[:-1] + r',"ver\u0064ict":"APPROVE"}',
            "reviewer": original.replace('"session_id":"test"', '"session_id":"first","session_id":"test"'),
            "finding": original.replace('"severity":"major"', '"severity":"major","severity":"minor"'),
            "location": original.replace('"location":null', '"location":{"file":"loop.py","line":1,"line":2}'),
        }
        for name, raw in cases.items():
            with self.subTest(name=name):
                def inspect_runs(runs):
                    outputs = list(runs.iterdir())
                    self.assertEqual(len(outputs), 1)
                    self.assertEqual((outputs[0] / "review.json").read_bytes(), raw.encode("utf-8"))
                    self.assertFalse((outputs[0] / "review-input.json").exists())
                result, calls = self.run_loop("review-empty", usage="none", review_text=raw, inspect_runs=inspect_runs)
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertIn("duplicate review JSON key", result.stderr)
                self.assertNotIn("review attribution replaced:", result.stdout)
                self.assertFalse(any(c[0] == "fid" and c[2][1:3] == ["review", "record"] for c in calls))
                self.assertFalse(any(c[0] == "review-input" for c in calls), "no round may be recorded")

    def test_review_utf8_input_size_boundary(self):
        limit = 1_048_576  # fid's UTF-8 input limit, including JSON syntax.
        for size in (limit - 1, limit, limit + 1):
            with self.subTest(size=size):
                review = reviewer_input("review-omitted")
                review.update(purpose="", findings=[])
                overhead = len(json.dumps(review, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
                count, remainder = divmod(size - overhead, len("é汉🐍".encode("utf-8")))
                review["purpose"] = "é汉🐍" * count + "x" * remainder
                raw = json.dumps(review, ensure_ascii=False, separators=(",", ":"))
                self.assertEqual(len(raw.encode("utf-8")), size)
                def inspect_runs(runs):
                    outputs = list(runs.iterdir())
                    self.assertEqual(len(outputs), 1)
                    self.assertEqual((outputs[0] / "review.json").read_bytes(), raw.encode("utf-8"))
                    self.assertEqual((outputs[0] / "review-input.json").read_bytes(), raw.encode("utf-8"))
                result, calls = self.run_loop("review-empty", usage="none", review_text=raw, inspect_runs=inspect_runs)
                if size <= limit:
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual([c[2] for c in calls if c[0] == "review-input"], [review])
                else:
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("invalid-argument", result.stderr)
                    self.assertFalse(any(c[0] == "review-input" for c in calls))

    def test_review_output_files_survive_recording_refusal(self):
        review = reviewer_input("review-mixed")
        review["dispositions"] += reviewer_input("review-unknown")["dispositions"]
        review["purpose"] = "Preserve the agent's café review."
        raw = json.dumps(review, ensure_ascii=False, indent=2).replace("\n", "\r\n") + "\r\n"
        selected = {"actor": "agent:astra-reviewer", "model": "openai/gpt-6.3-astra"}
        expected = {**review, "reviewer": {**review["reviewer"], **selected}, "dispositions": review["dispositions"][3:]}
        def inspect_runs(runs):
            outputs = list(runs.iterdir())
            self.assertEqual(len(outputs), 1)
            self.assertEqual((outputs[0] / "review.json").read_bytes(), raw.encode("utf-8"))
            recorded = (outputs[0] / "review-input.json").read_bytes()
            self.assertEqual(json.loads(recorded), expected)
            self.assertIn("café".encode("utf-8"), recorded)
        result, calls = self.run_loop("review-unknown", usage="none", review_text=raw, inspect_runs=inspect_runs,
                                      settings={"LOOP_REVIEWER_" + key.upper(): value for key, value in selected.items()})
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("invalid-argument", result.stderr)
        self.assert_attribution_replacement(result, review["reviewer"], selected)
        self.assertEqual([c[2] for c in calls if c[0] == "review-input"], [expected])
        record = next(c[2] for c in calls if c[0] == "fid" and c[2][1:3] == ["review", "record"])
        self.assertEqual(Path(record[record.index("--input") + 1]).name, "review-input.json")

    def test_review_input_links_preserve_original_output(self):
        review = reviewer_input("review-empty")
        review["purpose"] = "Preserve the agent's café review."
        raw = json.dumps(review, ensure_ascii=False, indent=2).replace("\n", "\r\n") + "\r\n"
        selected = {"actor": "agent:astra-reviewer", "model": "openai/gpt-6.3-astra"}
        expected = {**review, "reviewer": {**review["reviewer"], **selected}}
        for link in ("hard", "symlink"):
            with self.subTest(link=link):
                def inspect_runs(runs):
                    outputs = list(runs.iterdir())
                    self.assertEqual(len(outputs), 1)
                    original = outputs[0] / "review.json"
                    prepared = outputs[0] / "review-input.json"
                    self.assertEqual(original.read_bytes(), raw.encode("utf-8"))
                    self.assertFalse(prepared.is_symlink())
                    self.assertFalse(prepared.samefile(original))
                    self.assertEqual(json.loads(prepared.read_bytes()), expected)
                settings = {"LOOP_REVIEWER_" + key.upper(): value for key, value in selected.items()}
                settings["STUB_REVIEW_INPUT_LINK"] = link
                result, calls = self.run_loop("review-empty", usage="none", review_text=raw,
                                              inspect_runs=inspect_runs, settings=settings)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("none:", result.stdout)
                self.assert_attribution_replacement(result, review["reviewer"], selected)
                self.assertEqual([c[2] for c in calls if c[0] == "review-input"], [expected])
                records = [c[2] for c in calls if c[0] == "fid" and c[2][1:3] == ["review", "record"]]
                self.assertEqual(len(records), 1)
                self.assertEqual(Path(records[0][records[0].index("--input") + 1]).name, "review-input.json")

    def test_review_stream_settings(self):
        primary = {"actor": "agent:astra-reviewer", "model": "openai/gpt-6.3-astra",
                   "command": "agent --json --primary -m {model}", "usage": "codex"}
        separate = {"actor": "agent:sol-separate", "model": "openai/gpt-6.2-sol",
                    "command": "agent --json --separate -m {model}", "usage": "claude"}
        # Each field falls back independently, including command model formatting.
        for overrides in ({}, separate, *({key: value} for key, value in separate.items()), {"usage": "none"}):
            with self.subTest(overrides=overrides):
                settings = {"LOOP_REVIEWER_" + key.upper(): value for key, value in primary.items()}
                settings.update({"LOOP_SEPARATE_REVIEWER_" + key.upper(): value for key, value in overrides.items()})
                expected = [primary, {**primary, **overrides}]
                result, calls = self.run_loop("review-streams", settings=settings)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertNotIn("review attribution replaced:", result.stdout)
                self.assertNotIn("usage record failed", result.stderr)
                claims = [c[2] for c in calls if c[0] == "fid" and "--claim" in c[2]][:2]
                launches = [c[2] for c in calls if c[0] == "review-launch"]
                records = [c[2] for c in calls if c[0] == "review-input"]
                usage = [c[2] for c in calls if c[0] == "review-usage"]
                self.assertEqual(len(claims), 2)
                self.assertEqual(len(launches), 2)
                self.assertEqual(len(records), 2)
                self.assertNotEqual(launches[0]["session_id"], launches[1]["session_id"])
                expected_usage = []
                for index, (stream, config) in enumerate(zip(("primary", "separate"), expected)):
                    claim, launch, record = claims[index], launches[index], records[index]
                    self.assertEqual(claim[claim.index("--actor") + 1], config["actor"])
                    self.assertEqual(claim[claim.index("--model") + 1], config["model"])
                    self.assertEqual(launch["actor"], config["actor"])
                    self.assertEqual(launch["model"], config["model"])
                    self.assertEqual(launch["stream"], stream)
                    self.assertEqual(launch["args"], shlex.split(config["command"].format(model=config["model"].split("/", 1)[1]))[1:])
                    self.assertEqual(record["stream"], stream)
                    self.assertEqual(record["reviewer"], {key: launch[key] for key in ("actor", "model", "session_id")})
                    heartbeat = [c[2] for c in calls if c[0] == "fid" and c[2][1] == "heartbeat" and launch["hold"] in c[2]]
                    self.assertTrue(heartbeat)
                    self.assertTrue(all(args[args.index("--actor") + 1] == config["actor"] for args in heartbeat))
                    record_call = [c[2] for c in calls if c[0] == "fid" and c[2][1:3] == ["review", "record"]][index]
                    self.assertEqual(record_call[record_call.index("--actor") + 1], config["actor"])
                    if config["usage"] != "none":
                        expected_usage.append({"hold": launch["hold"], "actor": config["actor"], "model": config["model"], "stream": stream, "format": config["usage"]})
                self.assertEqual(usage, expected_usage)
                peeks = [c[2] for c in calls if c[0] == "fid" and c[2][1] == "next" and "--claim" not in c[2] and c[1].endswith("-review")]
                self.assertEqual([args[args.index("--actor") + 1] for args in peeks[:2]], [primary["actor"]] * 2)

    def test_review_restart_reuses_held_review(self):
        for actor in (None, "agent:sol-separate"):
            for stream in ("primary", "separate"):
                with self.subTest(actor=actor, stream=stream):
                    result, calls = self.run_loop("review-held-" + stream, settings={"LOOP_SEPARATE_REVIEWER_ACTOR": actor})
                    self.assertEqual(result.returncode, 0, result.stderr)
                    launches = [c[2] for c in calls if c[0] == "review-launch"]
                    self.assertEqual([launch["stream"] for launch in launches], ["primary", "separate"] if stream == "primary" else ["separate"])
                    self.assertEqual(launches[0]["hold"], "RCL-held")
                    self.assertEqual(launches[0]["actor"], actor if stream == "separate" and actor else "agent:sol-reviewer")
                    self.assertFalse(any(c[0] == "fid" and c[2][1] == "park" for c in calls))
                    peeks = [c[2] for c in calls if c[0] == "fid" and c[2][1] == "next" and "--claim" not in c[2] and c[1].endswith("-review")]
                    self.assertIn("agent:sol-reviewer", peeks[0])
                    if stream == "separate" and actor:
                        self.assertIn(actor, peeks[1], "recover the separate actor's live hold before looking for judge work")

    def test_review_claim_must_match_peek(self):
        for changed in ("task", "handoff", "stream", "to-primary"):
            with self.subTest(changed=changed):
                result, calls = self.run_loop("review-swap-" + changed, settings={"LOOP_SEPARATE_REVIEWER_ACTOR": "agent:sol-separate"})
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertIn("work selection changed task, hand-off or stream", result.stderr)
                self.assertFalse(any(c[0] == "agent" for c in calls))
                self.assertFalse(any(c[0] == "fid" and c[2][1] in ("heartbeat", "usage", "review") for c in calls))

    def test_review_and_judge_claim_none_reconciles(self):
        for role in ("review", "judge"):
            with self.subTest(role=role):
                result, calls = self.run_loop(role + "-swap-none", settings={"LOOP_SEPARATE_REVIEWER_ACTOR": "agent:sol-separate"})
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn('none: {"kind": "review"}', result.stdout)
                self.assertNotIn("loop stopped:", result.stderr)
                claims = [c[2] for c in calls if c[0] == "fid" and "--claim" in c[2]]
                self.assertEqual(len(claims), 1)
                self.assertIn("agent:sol-" + ("reviewer" if role == "review" else "judge"), claims[0])
                commands = [c[2][1] for c in calls if c[0] == "fid"]
                self.assertEqual(commands.count("done"), 2)
                self.assertEqual(commands[-2:], ["done", "status"])
                self.assertFalse(any(c[0] == "agent" for c in calls))
                self.assertFalse(set(commands) & {"heartbeat", "usage", "review", "park", "backup"})

    def test_review_and_judge_accept_id_only_claims(self):
        for scenario, stream in (("review-empty", "primary"), ("judge", "judge")):
            with self.subTest(stream=stream):
                result, calls = self.run_loop(scenario, usage="none")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("none:", result.stdout)
                claims = [c[2] for c in calls if c[0] == "claim-reply" and c[2]["kind"] != "none"]
                self.assertEqual(len(claims), 1)
                self.assertEqual(claims[0]["hold"], {"id": "RCL-123abc"})
                records = [c[2] for c in calls if c[0] == "review-input"]
                self.assertEqual(len(records), 1)
                self.assertEqual(records[0]["stream"], stream)
                self.assertTrue(any(c[0] == "agent" and c[2] != ["--version"] for c in calls))
                self.assertTrue(any(c[0] == "fid" and c[2][1] == "heartbeat" for c in calls))
                self.assertFalse(any(c[0] == "fid" and c[2][1] == "park" for c in calls))

    def test_review_output_uses_selected_attribution(self):
        primary = {"actor": "agent:astra-reviewer", "model": "openai/gpt-6.3-astra"}
        separate = {"actor": "agent:sol-separate", "model": "openai/gpt-6.2-sol"}
        settings = {"LOOP_REVIEWER_" + key.upper(): value for key, value in primary.items()}
        settings.update({"LOOP_SEPARATE_REVIEWER_" + key.upper(): value for key, value in separate.items()})
        for stream, selected in (("primary", primary), ("separate", separate)):
            for attribution in ("wrong-actor", "wrong-model", "missing-actor", "missing-model", "missing-attribution"):
                with self.subTest(stream=stream, attribution=attribution):
                    kind, field = attribution.split("-", 1)
                    result, calls = self.run_loop("review-" + kind + "-" + stream + "-" + field, settings=settings)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    launches = [c[2] for c in calls if c[0] == "review-launch" and c[2]["stream"] == stream]
                    self.assertEqual(len(launches), 1)
                    self.assertEqual({key: launches[0][key] for key in selected}, selected)
                    original = next(c[2] for c in calls if c[0] == "agent-review" and c[2]["stream"] == stream)
                    self.assert_attribution_replacement(result, original["reviewer"], selected)
                    expected = {**original, "reviewer": {**original["reviewer"], **selected}}
                    self.assertEqual([c[2] for c in calls if c[0] == "review-input" and c[2]["stream"] == stream], [expected])
                    record_call = next(c[2] for c in calls if c[0] == "fid" and c[2][1:3] == ["review", "record"])
                    self.assertEqual(record_call[record_call.index("--actor") + 1], selected["actor"])
                    usage = [c[2] for c in calls if c[0] == "review-usage" and c[2]["stream"] == stream]
                    self.assertEqual(usage, [{**selected, "stream": stream, "hold": launches[0]["hold"], "format": "codex"}])
                    self.assertNotIn("usage record failed", result.stderr)

    def assert_attribution_replacement(self, result, reviewer, selected):
        replacements = [f"reviewer.{field} {reviewer.get(field)!r} -> {value!r}"
                        for field, value in selected.items() if reviewer.get(field) != value]
        self.assertTrue(replacements, "fixture must need attribution replacement")
        self.assertEqual([line for line in result.stdout.splitlines() if line.startswith("review attribution replaced:")],
                         ["review attribution replaced: " + "; ".join(replacements)])

    def test_judge_output_uses_selected_attribution(self):
        selected = {"actor": "agent:sol-judge", "model": "openai/gpt-6.2-sol"}
        for attribution in ("wrong-actor", "wrong-model", "missing-actor", "missing-model", "missing-attribution"):
            with self.subTest(attribution=attribution):
                result, calls = self.run_loop("judge-" + attribution, usage="none", settings={
                    "LOOP_JUDGE_MODEL": selected["model"]})
                self.assertEqual(result.returncode, 0, result.stderr)
                original = next(c[2] for c in calls if c[0] == "agent-review")
                self.assert_attribution_replacement(result, original["reviewer"], selected)
                expected = {**original, "reviewer": {**original["reviewer"], **selected}}
                self.assertEqual([c[2] for c in calls if c[0] == "review-input"], [expected])
                record_call = next(c[2] for c in calls if c[0] == "fid" and c[2][1:3] == ["review", "record"])
                self.assertEqual(record_call[record_call.index("--actor") + 1], selected["actor"])
                self.assertFalse(any(c[0] == "fid" and c[2][1] == "park" for c in calls))

    def test_review_restart_rejects_changed_model(self):
        for actor in (None, "agent:sol-separate"):
            for stream in ("primary", "separate"):
                with self.subTest(actor=actor, stream=stream):
                    settings = {"LOOP_REVIEWER_MODEL": "openai/gpt-6.3-astra",
                                "LOOP_SEPARATE_REVIEWER_MODEL": "openai/gpt-6.2-sol",
                                "LOOP_SEPARATE_REVIEWER_ACTOR": actor}
                    setting = "LOOP_" + ("REVIEWER" if stream == "primary" else "SEPARATE_REVIEWER") + "_MODEL"
                    result, calls = self.run_loop("review-held-" + stream, settings=settings, held_model="openai/gpt-6.1-sol")
                    self.assertNotEqual(result.returncode, 0, result.stdout)
                    self.assertIn("review hold RCL-held uses model 'openai/gpt-6.1-sol'", result.stderr)
                    self.assertIn(setting + " selects " + repr(settings[setting]), result.stderr)
                    self.assertIn("restart with " + setting + "='openai/gpt-6.1-sol'", result.stderr)
                    self.assertIn("let the hold lapse", result.stderr)
                    claims = [c[2] for c in calls if c[0] == "fid" and "--claim" in c[2]]
                    self.assertEqual(len(claims), 1)
                    self.assertEqual(claims[0][claims[0].index("--model") + 1], settings[setting])
                    self.assertFalse(any(c[0] == "agent" for c in calls))
                    self.assertFalse(any(c[0] == "fid" and c[2][1] in ("heartbeat", "usage", "review", "park") for c in calls))

    def test_judge_claim_must_match_peek(self):
        for changed in ("task", "handoff"):
            with self.subTest(changed=changed):
                result, calls = self.run_loop("judge-swap-" + changed, settings={
                    "LOOP_SEPARATE_REVIEWER_ACTOR": "agent:sol-separate",
                    "LOOP_SEPARATE_REVIEWER_MODEL": "openai/gpt-6.2-sol",
                    "LOOP_SEPARATE_REVIEWER_COMMAND": "agent --json --separate -m {model}",
                    "LOOP_SEPARATE_REVIEWER_USAGE": "claude"})
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertIn("work selection changed task, hand-off or stream", result.stderr)
                claims = [c[2] for c in calls if c[0] == "fid" and "--claim" in c[2]]
                self.assertEqual(len(claims), 1)
                self.assertIn("agent:sol-judge", claims[0])
                self.assertEqual(claims[0][claims[0].index("--model") + 1], "openai/gpt-6.1-sol")
                self.assertFalse(any(c[0] in ("agent", "gh") for c in calls))
                self.assertFalse(any(c[0] == "fid" and c[2][1] in ("heartbeat", "usage", "review") for c in calls))

    def test_judge_restart_rejects_changed_model(self):
        result, calls = self.run_loop("judge-held", held_model="openai/gpt-6.1-sol", settings={
            "LOOP_JUDGE_MODEL": "openai/gpt-6.2-sol",
            "LOOP_JUDGE_USAGE": "codex",
            "LOOP_SEPARATE_REVIEWER_ACTOR": "agent:astra-separate",
            "LOOP_SEPARATE_REVIEWER_MODEL": "openai/gpt-6.3-astra"})
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("review hold RCL-held uses model 'openai/gpt-6.1-sol'", result.stderr)
        self.assertIn("LOOP_JUDGE_MODEL selects 'openai/gpt-6.2-sol'", result.stderr)
        self.assertIn("restart with LOOP_JUDGE_MODEL='openai/gpt-6.1-sol'", result.stderr)
        self.assertIn("let the hold lapse", result.stderr)
        claims = [c[2] for c in calls if c[0] == "fid" and "--claim" in c[2]]
        self.assertEqual(len(claims), 1)
        self.assertEqual(claims[0][claims[0].index("--actor") + 1], "agent:sol-judge")
        self.assertEqual(claims[0][claims[0].index("--model") + 1], "openai/gpt-6.2-sol")
        replies = [c[2] for c in calls if c[0] == "claim-reply"]
        self.assertEqual(replies[0]["hold"], {"id": "RCL-held", "model": "openai/gpt-6.1-sol"})
        self.assertFalse(any(c[0] in ("agent", "gh") for c in calls))
        self.assertFalse(any(c[0] == "fid" and c[2][1] in ("heartbeat", "usage", "review", "park") for c in calls))

    def test_separate_actor_startup_guards(self):
        for role in ("BUILDER", "JUDGE"):
            for actor in ("agent:sol-" + role.lower(), "agent:custom"):
                with self.subTest(role=role, actor=actor):
                    result, calls = self.run_loop("none", settings={"LOOP_" + role + "_ACTOR": actor, "LOOP_SEPARATE_REVIEWER_ACTOR": actor})
                    self.assertNotEqual(result.returncode, 0, result.stdout)
                    self.assertIn("separate reviewer actor must differ from builder and judge", result.stderr)
                    self.assertEqual(calls, [], "invalid actors must fail before any fid call")
        result, calls = self.run_loop("none", settings={"LOOP_SEPARATE_REVIEWER_USAGE": "invalid"})
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("invalid separate_reviewer usage format", result.stderr)
        self.assertEqual(calls, [])

    def test_review_context_findings(self):
        findings = []
        for finding_id, severity, opened in (("RND-123abc-1", "major", False),
                                             ("RND-123abc-2", "minor", True),
                                             ("RND-123abc-3", "major", True),
                                             ("RND-456def-1", "nit", False),
                                             ("RND-123abc-4", "minor", False),
                                             ("RND-123abc-5", "nit", True),
                                             ("RND-123abc-6", "nit", False)):
            findings.append({"id": finding_id, "profile": "code", "severity": severity, "open": opened,
                             "summary": "summary:" + finding_id, "location": None,
                             "evidence": "evidence:" + finding_id, "fix": "fix:" + finding_id,
                             "responses": [{"actor": "agent:builder", "text": "response:" + finding_id}]})
        reviews = {"task_id": "FID-123abc", "rounds": [
            {"id": "RND-123abc", "stream": "primary", "current": False,
             "purpose": "primary round sentinel", "findings": [f for f in findings if f["id"].startswith("RND-123abc-")]},
            {"id": "RND-456def", "stream": "separate", "current": False,
             "purpose": "separate round sentinel", "findings": [findings[3]]}]}
        reply = {"kind": "review", "task": {"id": "FID-123abc"}, "hold": {"id": "RCL-123abc"},
                 "review": {"stream": "primary", "required_profiles": ["code"], "findings": findings,
                            "handoff": {"id": "HOF-123abc", "head": "unused", "base": "unused", "pr": "unused"}}}
        shown = {"issue": {"id": "FID-123abc", "spec_md_path": None}, "handoff": None}
        def fid_reply(cwd, command, *args):
            return json.loads(json.dumps({"show": shown, "review": reviews,
                                          "heartbeat": {"heartbeat_interval_seconds": 300}}[command]))
        real_run = loop.run
        def run_reply(cwd, *args):
            if args[0] == "gh":
                self.assertEqual(role, "judge")
                self.assertEqual(args[:3], ("gh", "pr", "view"))
                self.assertEqual(args[3], work["review"]["handoff"]["pr"])
                return json.dumps(JUDGE_PR)
            return real_run(cwd, *args)

        with tempfile.TemporaryDirectory(prefix="fid-loop-context-") as tmp:
            root = Path(tmp)
            isolated = isolated_env(root)
            subprocess.run(["git", "init", "-q", "--template=", "-b", "main", str(root)],
                           env=isolated, check=True)
            child = root / "agent.py"
            child.write_text('import os, pathlib, sys\n'
                             'assert "GIT_CALLER_SENTINEL" not in os.environ\n'
                             'if sys.argv[1:] == ["--version"]: print("stub-agent 1")\n'
                             'else: pathlib.Path(os.environ["LOOP_REPORT"]).write_text(sys.stdin.read())\n')
            for role, stream in (("reviewer", "separate"), ("reviewer", "primary"),
                                 ("judge", "judge"), ("builder", "primary")):
                with self.subTest(role=role, stream=stream):
                    work = json.loads(json.dumps(reply))
                    work["review"]["stream"] = stream
                    work["kind"] = "judge" if role == "judge" else "rework" if role == "builder" else "review"
                    work.update({"worktree": str(root),
                                 "epic": {"id": "FID-epic", "title": "Selected epic", "summary": "Epic summary",
                                          "progress": {"done": 1, "total": 2}},
                                 "answer": {"question_id": "QST-123abc", "question": "Which option?",
                                            "text": "Use the first option", "decision_id": "PDN-123abc",
                                            "actor": "human:mark"},
                                 "waiting": None,
                                 "rework_allowance": {"decision_id": "PDN-456def", "rounds": 1,
                                                      "reason": "Address the findings", "actor": "human:mark",
                                                      "at": "2026-12-31T00:00:00Z"}})
                    if role == "builder":
                        work["rework"] = {"cause": "default-conflict", "default_ref": "origin/main",
                                          "default_commit": "base", "handoff_id": "HOF-123abc",
                                          "head": "head", "conflicting_paths": ["file.py"]}
                        work["ci_failure"] = {"handoff_id": "HOF-123abc", "head": "head", "check": "quality",
                                              "run_id": 123, "attempt": 1, "url": "https://example.test/run/123"}
                    expected_work = json.loads(json.dumps(work))
                    work["queue"] = [{"id": "FID-other", "summary": "Unrelated task queue sentinel",
                                      "reason": "held-elsewhere"}]
                    output = root / (role + "-" + stream)
                    output.mkdir()
                    env = {"LOOP_" + role.upper() + "_COMMAND": shlex.join([sys.executable, str(child)]),
                           "LOOP_" + role.upper() + "_USAGE": "none", **isolated}
                    original_work = json.dumps(work)
                    with mock.patch.object(loop, "fid", side_effect=fid_reply), mock.patch.object(loop, "run", side_effect=run_reply), mock.patch.dict(os.environ, env, clear=True):
                        context = loop.agent(root, role, "agent:test", "openai/test", work, output)
                    saved = json.loads((output / "context.json").read_text())
                    prompt = (output / "prompt.md").read_text()
                    self.assertEqual(context, saved)
                    self.assertEqual(prompt, (output / "report.md").read_text())
                    self.assertIn(json.dumps(saved), prompt)
                    self.assertEqual(json.dumps(work), original_work, "context must not mutate the next reply")
                    self.assertNotIn("queue", saved["work"])
                    self.assertNotIn("Unrelated task queue sentinel", prompt)
                    expected = [findings[2], findings[3]] if stream == "separate" else findings
                    expected_work["review"]["findings"] = expected
                    self.assertEqual(saved["work"], expected_work)
                    for finding in findings:
                        for value in (finding["summary"], finding["evidence"], finding["fix"], finding["responses"][0]["text"]):
                            if finding in expected:
                                self.assertIn(value, prompt)
                            else:
                                self.assertNotIn(value, prompt)
                    if stream == "separate":
                        self.assertEqual(saved["reviews"]["rounds"], [reviews["rounds"][1]])
                        self.assertNotIn("primary round sentinel", prompt)
                    else:
                        self.assertEqual(saved["reviews"], reviews)
                    if role == "judge":
                        self.assertEqual(saved["receipts"], shown)
                        self.assertEqual(saved["pr"], JUDGE_PR)
                    else:
                        self.assertNotIn("pr", saved)
                    if role == "reviewer":
                        self.assert_reviewer_guidance(prompt)

    def test_retryable_refusals(self):
        failure = {"contract_version":"fid-cli.v2", "operation":"task.start", "ok":False,
                   "error":{"code":"lock-unavailable", "retryable":True}}
        success = {"contract_version":"fid-cli.v2", "operation":"task.start", "ok":True,
                   "result":{"task_id":"FID-123abc", "hold_id":"HLD-123abc", "status":"in_progress"}}
        args = ("start", "--hold", "HLD-123abc", "--idempotency-key", "same-key")
        malformed_errors = {"missing-code": {"retryable": True},
                            "missing-retryable": {"code": "lock-unavailable"},
                            "null-error": None, "string-error": "lock-unavailable",
                            "list-error": [], "boolean-error": True, "number-error": 4}
        for field, values in (("code", (None, 4, True, [], {})),
                              ("retryable", (None, 0, 1, "true", [], {}))):
            for value in values:
                malformed_errors[f"{field}={value!r}"] = {**failure["error"], field: value}
        for scenario in ("success", "persistent", "nonretryable", "wrong-contract", "wrong-operation",
                         "missing-error", *malformed_errors):
            with self.subTest(scenario=scenario):
                envelope = json.loads(json.dumps(failure))
                if scenario == "nonretryable": envelope["error"]["retryable"] = False
                if scenario == "wrong-contract": envelope["contract_version"] = "fid-cli.future"
                if scenario == "wrong-operation": envelope["operation"] = "task.done"
                if scenario == "missing-error": del envelope["error"]
                if scenario in malformed_errors: envelope["error"] = malformed_errors[scenario]
                now, delays, calls = [0], [], []
                def execute(argv, **kwargs):
                    calls.append(argv)
                    self.assertLessEqual(len(calls), 16, "retry stop bound")
                    ok = scenario != "persistent" and len(calls) == (4 if scenario == "success" else 2)
                    return subprocess.CompletedProcess(argv, 0 if ok else 4,
                        json.dumps(success) if ok else "", "" if ok else json.dumps(envelope))
                def sleep(delay):
                    delays.append(delay)
                    now[0] += delay
                output = io.StringIO()
                with mock.patch.object(loop.sp, "run", side_effect=execute), mock.patch.object(loop.time, "monotonic", side_effect=lambda:now[0]), mock.patch.object(loop.time, "sleep", side_effect=sleep), contextlib.redirect_stderr(output):
                    if scenario == "success":
                        self.assertEqual(loop.fid(".", *args), success["result"])
                    else:
                        with self.assertRaisesRegex(RuntimeError, "fid .*start"):
                            loop.fid(".", *args)
                if scenario == "success":
                    self.assertEqual(delays, [1,2,4])
                elif scenario == "persistent":
                    self.assertEqual(delays, [1,2,4,8,16,30,30,30,30,29])
                    self.assertEqual(sum(delays), 180)
                    self.assertIn("retry budget exhausted", output.getvalue())
                else:
                    self.assertEqual(delays, [])
                    self.assertEqual(len(calls), 1)
                self.assertTrue(all(call == calls[0] for call in calls))
                self.assertEqual(output.getvalue().count("retrying"), len(delays))

    def test_judge_role(self):
        result,calls=self.run_loop("judge",usage="none")
        self.assertEqual(result.returncode,0,result.stderr)
        claims=[c[2] for c in calls if c[0]=="fid" and "--claim" in c[2]]
        self.assertIn("agent:sol-judge",claims[0])
        pr_read = next(i for i, call in enumerate(calls) if call[0] == "gh")
        agent_launch = next(i for i, call in enumerate(calls) if call[0] == "agent")
        self.assertLess(pr_read, agent_launch)
        self.assertTrue(any(c[0]=="fid" and c[2][1:3]==["review","record"] for c in calls))
        recorded = next(c[2] for c in calls if c[0] == "review-input")
        self.assertEqual(recorded["profiles"], ["merge"])
        self.assertEqual(recorded["verdict"], "HOLD")
        self.assertEqual(recorded["reason"], "Required merge evidence is incomplete.")
        self.assertTrue(recorded["purpose"])
        self.assertTrue(recorded["verification"])
        self.assertEqual(recorded["findings"], [])
        self.assertNotIn("review attribution replaced:", result.stdout)
        self.assertFalse(any(c[0]=="fid" and c[2][1] in ("check","handoff","start","park") for c in calls))

    def test_judge_pr_failure(self):
        for scenario, diagnostic in (("judge-pr-failure", "PR snapshot unavailable"),
                                     ("judge-pr-invalid", "Expecting property name")):
            with self.subTest(scenario=scenario):
                result, calls = self.run_loop(scenario, usage="none")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(diagnostic, result.stderr)
                self.assertTrue(any(c[0] == "gh" for c in calls))
                self.assertFalse(any(c[0] == "agent" for c in calls))
                self.assertFalse(any(c[0] == "fid" and c[2][1:3] == ["review", "record"] for c in calls))

    def test_judge_markdown_guidance(self):
        prompt = " ".join((SOURCE / "prompts/judge.md").read_text().split())
        for instruction in ("GitHub Markdown", "in every text field", "`backticks`", "whole diff", "MERGE", "HOLD", "shadow", "LOOP_REVIEW",
                            "context.pr", "GitHub is not reachable from your sandbox"):
            with self.subTest(instruction=instruction):
                self.assertIn(instruction, prompt)

    def test_reviewer_markdown_guidance(self):
        self.assert_reviewer_guidance((SOURCE / "prompts/reviewer.md").read_text())

    def assert_reviewer_guidance(self, prompt):
        prompt = " ".join(prompt.split())
        for instruction in ("GitHub Markdown", "in every text field", "commands, file paths, test names, flags, identifiers and literal output",
                            "`backticks`", "short Markdown list", "one command per item with its result", "concise evidence",
                            ".codex/agents/reviewer.toml", ".claude/agents/reviewer.md",
                            ".agents/skills/review-<profile>/SKILL.md", "code uses review-code",
                            "test-adequacy uses review-test-adequacy",
                            "This prompt's fid JSON output replaces the reviewer's final Markdown format.",
                            "The loop supplies no PR description.",
                            "The task's acceptance criteria and the approved brief state the claim",
                            "The hand-off (`work.review.handoff.id`) is fid's record that the lane's required checks passed on this head.",
                            "Use LOOP_MODEL from the loop's settings for the model attribution.",
                            "A missing PR body is not a finding in this loop."):
            with self.subTest(instruction=instruction):
                self.assertIn(instruction, prompt)

    def test_builder_check_guidance(self):
        prompt = " ".join((SOURCE / "prompts/builder.md").read_text().split())
        for instruction in ('.agents/skills/build/SKILL.md', "AGENTS.md names its test commands", 'After the last commit',
                            '"$LOOP_FID" --json check --hold "$LOOP_HOLD" --actor "$LOOP_ACTOR"',
                            '--idempotency-key "$LOOP_SESSION-check-<n>"', 'attempts from 1',
                            'fix, commit and run it again', "each check's name, outcome and last output line",
                            'When a command such as `fid check` is still running, wait for up to 5 minutes in a single call',
                            'The wait ends as soon as the command does',
                            'Repeat only if the command is still running when the wait ends', 'Avoid frequent short checks',
                            'outside the task', 'exit nonzero', 'live ledger', 'own hold', 'waiting park'):
            with self.subTest(instruction=instruction):
                self.assertIn(instruction, prompt)
        self.assertNotIn("Run the repository's required checks", prompt)
        for project_command in ('go test -run', 'internal/journal', 'cmd/fid', 'internal/export', 'make test'):
            self.assertNotIn(project_command, prompt)

    def test_builder_fid_default(self):
        result, calls = self.run_loop("answer-before-check", usage="none", default_fid=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("check-probe-stopped", result.stderr)
        self.assertTrue(any(c[0] == "fid" and c[2][1] == "check" for c in calls))

    def test_show_check_contract_guards(self):
        check = {"name": "test", "required": True, "satisfied": False}
        for missing in ("checks", "name", "required", "satisfied"):
            with self.subTest(missing=missing):
                result = {"issue": None, "handoff": None, "checks": [dict(check)]}
                if missing == "checks": del result[missing]
                else: del result["checks"][0][missing]
                reply = {"contract_version": "fid-cli.v2", "operation": "issue.show", "ok": True, "result": result}
                with mock.patch.object(loop.sp, "run", return_value=subprocess.CompletedProcess([], 0, json.dumps(reply), "")):
                    with self.assertRaisesRegex(RuntimeError, missing):
                        loop.fid(".", "show", "FID-123abc")

    def test_codex_usage_requires_json_at_startup(self):
        for role in ("BUILDER", "REVIEWER", "JUDGE", "SEPARATE_REVIEWER"):
            for usage in ("codex", None):
                for command in ("--json", "agent", "agent --json=false", "agent --json-output", 'agent "text --json"'):
                    with self.subTest(role=role, usage=usage, command=command):
                        result, calls = self.run_loop("none", settings={
                            "LOOP_" + role + "_COMMAND": command,
                            "LOOP_" + role + "_USAGE": usage})
                        self.assertNotEqual(result.returncode, 0, result.stdout)
                        self.assertIn("loop stopped:", result.stderr)
                        self.assertIn("LOOP_" + role + "_COMMAND", result.stderr)
                        self.assertIn("LOOP_" + role + "_USAGE=codex", result.stderr)
                        self.assertIn("--json", result.stderr)
                        self.assertEqual(calls, [], "invalid settings must fail before fid, gh or agents run")

    def test_agent_usage_configuration_accepts_valid_commands(self):
        for role in ("BUILDER", "REVIEWER", "JUDGE", "SEPARATE_REVIEWER"):
            for usage, command in (("codex", None), (None, None), ("codex", 'agent "--json"'),
                                   ("none", "agent"), ("claude", "agent --output-format json")):
                with self.subTest(role=role, usage=usage, command=command):
                    result, calls = self.run_loop("none", settings={
                        "LOOP_" + role + "_COMMAND": command,
                        "LOOP_" + role + "_USAGE": usage})
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertTrue(any(c[0] == "fid" and c[2][1] == "next" for c in calls))

    def test_empty_agent_commands_refused_at_startup(self):
        for role in ("BUILDER", "REVIEWER", "JUDGE", "SEPARATE_REVIEWER"):
            for usage in ("codex", "claude", "none"):
                for command in ("", " \t\n", "''"):
                    with self.subTest(role=role, usage=usage, command=command):
                        setting = "LOOP_" + role + "_COMMAND"
                        result, calls = self.run_loop("none", settings={setting: command, "LOOP_" + role + "_USAGE": usage})
                        self.assertNotEqual(result.returncode, 0, result.stdout)
                        self.assertIn(setting + " must name an executable", result.stderr)
                        self.assertEqual(calls, [], "empty commands must fail before fid, gh or agents run")

    def run_loop(self, scenario, usage="codex", version_failure=False, usage_failure=False, default_fid=False, settings=None, held_model=None, review_text=None, inspect_runs=None):
        with tempfile.TemporaryDirectory(prefix="fid-loop-selftest-") as tmp:
            root = Path(tmp) / "build"
            root.mkdir()
            git_env = isolated_env(root)
            subprocess.run(["git", "init", "-q", "--template=", "-b", "main", str(root)], env=git_env, check=True)
            subprocess.run(["git", "-C", str(root), "-c", "user.name=Mark", "-c", "user.email=",
                            "commit", "-qm", "fixture", "--allow-empty"], env=git_env, check=True)
            subprocess.run(["git", "-C", str(root), "update-ref", "refs/remotes/origin/main", "HEAD"], env=git_env, check=True)
            subprocess.run(["git", "-C", str(root), "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main"], env=git_env, check=True)
            if scenario in ANSWER_SCENARIOS:
                subprocess.run(["git", "-C", str(root), "switch", "-qc", "test-task"], env=git_env, check=True)
            bin_dir = root / ".git" / "stubs"
            bin_dir.mkdir()
            if review_text is not None:
                (root / ".git" / "stub-review.json").write_bytes(review_text.encode("utf-8"))
            if scenario in HEARTBEAT_SCENARIOS:
                for name in ("agent-ready", "renewing", "agent-exit"):
                    os.mkfifo(root / ".git" / name)
            for name in ("fid", "gh", "agent", "codex", "claude"):
                script = bin_dir / name
                script.write_text('#!/bin/sh\nexec ' + shlex.join([sys.executable, str(STUB_SOURCE), name]) + ' "$@"\n')
                script.chmod(0o700)
            env = {**git_env, "PATH": str(bin_dir) + os.pathsep + os.environ["PATH"],
                   "STUB_ROOT": str(root / ".git"),
                   "LOOP_JUDGE_ACTOR": "agent:sol-judge", "LOOP_JUDGE_MODEL": "openai/gpt-6.1-sol",
                   "LOOP_BUILDER_USAGE": usage, "LOOP_REVIEWER_USAGE": usage, "LOOP_JUDGE_USAGE": "none",
                   "STUB_VERSION_FAILURE": str(int(version_failure)), "STUB_USAGE_FAILURE": str(int(usage_failure)), "STUB_SCENARIO": scenario, "LOOP_FID": str(bin_dir / "fid"),
                   "LOOP_BUILDER_COMMAND": shlex.join([str(bin_dir / "agent"), "--json"]), "LOOP_REVIEWER_COMMAND": shlex.join([str(bin_dir / "agent"), "--json"]), "LOOP_JUDGE_COMMAND": shlex.join([str(bin_dir / "agent"), "--json"]),
                   "LOOP_GH_REPO": "test/project", "XDG_CONFIG_HOME": str(root / "config")}
            env["LOOP_EPIC"] = ""
            if default_fid:
                del env["LOOP_FID"]
            if scenario == "same-actors":
                env["LOOP_REVIEWER_ACTOR"] = env["LOOP_BUILDER_ACTOR"] = "agent:same"
            if scenario == "epic":
                env["LOOP_EPIC"] = "FID-abcdef"
            if scenario in ("epic-verify", "ready-scoped"):
                env["LOOP_EPIC"] = "FID-epic"
            for key, value in (settings or {}).items():
                if value is None:
                    env.pop(key, None)
                else:
                    env[key] = value
            if scenario.startswith("review-held-") or scenario == "judge-held":
                stream = "judge" if scenario == "judge-held" else scenario.removeprefix("review-held-")
                role = "JUDGE" if stream == "judge" else "REVIEWER"
                actor = env.get("LOOP_" + role + "_ACTOR", "agent:sol-" + role.lower())
                model = env.get("LOOP_" + role + "_MODEL", "openai/gpt-6.1-sol")
                if stream == "separate":
                    actor = env.get("LOOP_SEPARATE_REVIEWER_ACTOR", actor)
                    model = env.get("LOOP_SEPARATE_REVIEWER_MODEL", model)
                (root / ".git/RCL-held").write_text(json.dumps({"actor": actor, "model": model if held_model is None else held_model, "stream": stream, "hold": "RCL-held"}))
            # The caller or project check owns the watchdog for the self-test.
            # A per-scenario wall-clock budget flakes when other work uses CPU.
            result = subprocess.run([sys.executable, str(SOURCE / "loop.py")], cwd=root, env=env,
                                    capture_output=True, text=True)
            calls_path = root / ".git" / "calls"
            calls = [json.loads(line) for line in calls_path.read_text().splitlines()] if calls_path.exists() else []
            if inspect_runs:
                inspect_runs(root / ".git" / "fid-loop" / "runs")
            return result, calls

    def test_finding_recording_guards(self):
        for scenario, diagnostic in (("answers-missing", "answers.json"), ("answers-invalid", "answers.json"),
                                     ("answer-refused", "invalid-argument"), ("answer-wrong-operation", "unexpected operation"),
                                     ("answer-missing-field", "text"), ("answer-before-check", "check-probe-stopped"),
                                     ("answer-other-actor", "check-probe-stopped")):
            with self.subTest(scenario=scenario):
                result, calls = self.run_loop(scenario, usage="none")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(diagnostic, result.stderr)
                commands = [c[2][1] for c in calls if c[0] == "fid"]
                if scenario in ("answer-before-check", "answer-other-actor"):
                    self.assertLess(commands.index("finding"), commands.index("check"))
                else:
                    self.assertNotIn("check", commands)
                self.assertEqual(commands[-2:], ["park", "backup"])

    def test_guards(self):
        for scenario, diagnostic in (("version", "fid-cli.future"), ("unknown", "future-work"),
                                     ("unknown-wait", "future-wait"), ("empty", "empty"),
                                     ("malformed", "{bad-json"), ("missing", "answer"),
                                     ("wrong-operation", "operation"),
                                     ("missing-nested", "id"), ("empty-done", "empty"),
                                     ("nonzero", "internal-error"),
                                     ("heartbeat", "hold-not-current")):
            with self.subTest(scenario=scenario):
                result, calls = self.run_loop(scenario)
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertIn(diagnostic, result.stderr)
                if scenario == "heartbeat":
                    self.assertGreaterEqual(sum(c[0] == "fid" and "heartbeat" in c[2] for c in calls), 2)
                else:
                    self.assertFalse(any(c[0] == "agent" for c in calls))
                    if scenario != "empty-done":
                        self.assertEqual([c[2][1] for c in calls if c[0] == "fid"], ["next"])

    def test_usage_is_attempted_after_failed_agent_before_park(self):
        result, calls = self.run_loop("slow-heartbeat")
        self.assertNotEqual(result.returncode, 0)
        commands = [c[2][1] for c in calls if c[0] == "fid"]
        self.assertIn("usage", commands)
        self.assertLess(commands.index("usage"), commands.index("park"))
        usage = next(c[2] for c in calls if c[0] == "fid" and c[2][1] == "usage")
        self.assertEqual(usage[2], "record")
        self.assertIn("usage:", result.stdout)
        self.assertNotIn("usage record failed", result.stderr)
        self.assertEqual(usage[usage.index("--tool-version") + 1], "codex-cli 0.172.0")
        self.assertEqual(usage[usage.index("--hold") + 1], "HLD-123abc")
        self.assertEqual(usage[usage.index("--tool") + 1], "codex")

    def test_usage_none_version_failure_and_record_failure(self):
        result, calls = self.run_loop("slow-heartbeat", usage="none")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(any(c[0] == "fid" and c[2][1] == "usage" for c in calls))
        result, calls = self.run_loop("slow-heartbeat", version_failure=True)
        usage = next(c[2] for c in calls if c[0] == "fid" and c[2][1] == "usage")
        self.assertNotIn("--tool-version", usage)
        self.assertIn("usage:", result.stdout)
        result, calls = self.run_loop("slow-heartbeat", usage_failure=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("usage record failed", result.stderr)
        self.assertIn("agent failed", result.stderr)
        self.assertEqual([c[2][1] for c in calls if c[0] == "fid"][-2:], ["park", "backup"])

    def test_epic_verify_once_and_in_scope(self):
        result, calls = self.run_loop("epic-verify")
        self.assertEqual(result.returncode, 0, result.stderr)
        attempts = [c for c in calls if c[0] == "fid" and "epic" in c[2]]
        self.assertEqual(len(attempts), 1, attempts)
        self.assertIn("FID-epic", attempts[0][2])
        self.assertIn("agent:sol-builder", attempts[0][2])
        self.assertIn("failed", result.stdout)

    def test_none_and_every_done_outcome(self):
        result, calls = self.run_loop("none")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("waiting-for-you", result.stdout)
        for status in ("waiting", "completed", "refused", "github-unavailable"):
            self.assertIn(status, result.stdout)
        self.assertEqual(sum(c[0] == "fid" and "done" in c[2] for c in calls), 2)
        self.assertFalse(any(c[0] == "agent" for c in calls))

    def test_transport_and_selection_guards(self):
        for scenario, diagnostic in (("nonzero-success", "exit 7"), ("false-ok", "command failure"),
                                     ("result-null", "result must be an object"),
                                     ("none-task", "missing task/hold"), ("none-hold", "missing task/hold"),
                                     ("work-no-task", "missing task/hold"), ("claim-no-hold", "missing task/hold"),
                                     ("unknown-done", "unknown done outcome"),
                                     ("same-actors", "actors must differ"), ("role-change", "work selection changed roles")):
            with self.subTest(scenario=scenario):
                result, calls = self.run_loop(scenario)
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertIn(diagnostic, result.stderr)
                self.assertFalse(any(c[0] == "agent" for c in calls))
                if scenario in ("nonzero-success", "false-ok", "result-null", "none-task", "none-hold", "work-no-task"):
                    self.assertIn("reply=", result.stderr)

    def test_epic_scopes_every_selection(self):
        result, calls = self.run_loop("epic")
        self.assertEqual(result.returncode, 0, result.stderr)
        selections = [c for c in calls if c[0] == "fid" and c[2][1] == "next"]
        self.assertEqual(len(selections), 4)
        self.assertEqual(len({c[1] for c in selections}), 2)
        for _, _, args in selections:
            self.assertIn("--epic", args)
            self.assertEqual(args[args.index("--epic") + 1], "FID-abcdef")

    def test_draft_readiness_scope_at_startup_and_idle(self):
        for scenario in ("ready-scoped", "ready-unscoped"):
            with self.subTest(scenario=scenario):
                result, calls = self.run_loop(scenario)
                self.assertEqual(result.returncode, 0, result.stderr)
                batches = [[]]
                for name, _, args in calls:
                    if name == "fid" and args[1] == "status":
                        batches.append([])
                    elif name == "gh":
                        batches[-1].append(args)
                expected = {task for task, (kind, epic, _) in READY_TASKS.items()
                            if kind in ("merge", "approval") and (scenario == "ready-unscoped" or epic == "FID-epic")}
                self.assertEqual(len(batches), 3, "startup and idle must both reconcile")
                for batch in batches[1:]:
                    viewed = {args[2].rsplit("/", 1)[1] for args in batch if args[:2] == ["pr", "view"]}
                    self.assertEqual(viewed, expected)
                    self.assertTrue(all(args[3:5] == ["--repo", "test/project"] for args in batch))
                readied = [args[2].rsplit("/", 1)[1] for args in batches[1] if args[:2] == ["pr", "ready"]]
                self.assertCountEqual(readied, expected - {"FID-already-ready"})
                self.assertFalse(any(args[:2] == ["pr", "ready"] for args in batches[2]), "idle must leave ready PRs alone")

    def test_heartbeat_finishes_before_parking(self):
        result, calls = self.run_loop("slow-heartbeat")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("agent failed", result.stderr)
        events = [c[0] for c in calls]
        self.assertLess(events.index("agent-ready"), events.index("heartbeat-started"))
        self.assertLess(events.index("heartbeat-started"), events.index("agent-exiting"))
        self.assertLess(events.index("agent-exiting"), events.index("heartbeat-finished"))
        finished = next((i for i, c in enumerate(calls) if c[0] == "heartbeat-finished"), None)
        park = next((i for i, c in enumerate(calls) if c[0] == "fid" and c[2][1] == "park"), None)
        self.assertIsNotNone(finished, calls)
        self.assertIsNotNone(park, calls)
        self.assertLess(finished, park, calls)

    def test_heartbeat_failure_stops_a_waiting_agent(self):
        result, calls = self.run_loop("heartbeat")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("hold-not-current", result.stderr)
        events = [c[0] for c in calls]
        self.assertLess(events.index("agent-ready"), events.index("heartbeat-failed"))
        self.assertNotIn("agent-completed", events)

    def test_agent_waits_for_in_flight_heartbeat_before_usage(self):
        for exit_code in (42, 0):
            with self.subTest(exit_code=exit_code):
                self.assert_agent_waits_for_renewal(exit_code)

    def test_failed_renewal_after_successful_agent_blocks_publishing(self):
        self.assert_agent_waits_for_renewal(0, renewal_fails=True)

    def assert_agent_waits_for_renewal(self, exit_code, renewal_fails=False):
        renewing, release, finished = threading.Event(), threading.Event(), threading.Event()
        workers, observations, publishing = [], [], []
        real_thread = threading.Thread

        class HeldRenewal(real_thread):
            def __init__(self, **kwargs):
                super().__init__(**kwargs)
                workers.append(self)

            def join(self):
                # Hold the renewal in flight until cleanup waits for it. This
                # proves ordering without relying on the scheduler or a sleep.
                release.set()
                super().join()

        def fid_reply(cwd, command, *args):
            if command == "next":
                return work
            if command == "done":
                return {"outcomes": []}
            if command == "status":
                return {"needs_you": []}
            if command == "start":
                return {}
            if command == "show":
                return {"issue": {"id": "FID-123abc", "spec_md_path": None, "title": "Test task"},
                        "checks": [{"name": "test", "required": True, "satisfied": True}]}
            if command == "review":
                return {"rounds": []}
            if command == "heartbeat":
                if threading.current_thread() is not threading.main_thread():
                    renewing.set()
                    release.wait()
                    finished.set()
                    if renewal_fails:
                        raise RuntimeError("hold-not-current after agent exit")
                return {"heartbeat_interval_seconds": 0}
            if command == "usage":
                observations.append(finished.is_set())
                return {}
            if command == "handoff":
                publishing.append(command)
            raise AssertionError(command)

        def run_reply(cwd, *args):
            if args[:2] == ("git", "push") or args[0] == "gh":
                publishing.append(args)
                raise AssertionError("publishing began")
            if args[:3] == ("git", "status", "--porcelain"):
                return ""
            if args[:3] == ("git", "branch", "--show-current"):
                return "FID-123abc-test-task"
            if args[:3] == ("git", "symbolic-ref", "refs/remotes/origin/HEAD"):
                return "refs/remotes/origin/main"
            return tmp

        child = mock.Mock(pid=1, returncode=exit_code)
        def exited_agent():
            renewing.wait()
            return exit_code
        child.poll.side_effect = exited_agent
        def launch_agent(*args, **kwargs):
            Path(kwargs["env"]["LOOP_REPORT"]).write_text("Report\n")
            return child
        with tempfile.TemporaryDirectory(prefix="fid-loop-join-") as tmp:
            root = Path(tmp)
            env = isolated_env(root)
            work = {"kind": "new", "task": {"id": "FID-123abc"}, "hold": {"id": "HLD-123abc"}}
            try:
                with mock.patch.dict(os.environ, env, clear=True), \
                     mock.patch.object(loop, "REPO", "test/project"), \
                     mock.patch.object(loop, "ACTIVE", None), \
                     mock.patch.object(loop, "fid", side_effect=fid_reply), \
                     mock.patch.object(loop, "run", side_effect=run_reply), \
                     mock.patch.object(loop, "agent_settings", return_value=(["stub-agent"], "codex")), \
                     mock.patch.object(loop.sp, "run", return_value=subprocess.CompletedProcess([], 0, "stub 1", "")), \
                     mock.patch.object(loop.sp, "Popen", side_effect=launch_agent), \
                     mock.patch.object(loop.os, "killpg"), \
                     mock.patch.object(loop.threading, "Thread", HeldRenewal), \
                     contextlib.redirect_stdout(io.StringIO()):
                    if renewal_fails:
                        with self.assertRaisesRegex(RuntimeError, "hold-not-current after agent exit"):
                            loop.main()
                    elif exit_code:
                        with self.assertRaisesRegex(RuntimeError, "agent failed"):
                            loop.agent(root, "builder", "agent:test", "openai/test", work, root)
                    else:
                        loop.agent(root, "builder", "agent:test", "openai/test", work, root)
            finally:
                release.set()
                for worker in workers:
                    real_thread.join(worker)
        self.assertEqual(observations, [True], "usage was recorded before the renewal finished")
        self.assertEqual(publishing, [], "a failed renewal must stop before publishing")

    def test_scenario_survives_scheduler_pause(self):
        # Model the harness losing CPU for a minute between subprocess polls.
        # This is not a deadline the loop promises; its real deadlines stay real.
        now = [0]
        def clock():
            now[0] += 60
            return now[0]
        with mock.patch.object(subprocess, "_time", side_effect=clock):
            result, calls = self.run_loop("none")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(any(c[0] == "fid" for c in calls))

    def test_failure_cleanup_reports_errors_and_attempts_backup(self):
        for scenario in ("park-failure", "backup-failure"):
            with self.subTest(scenario=scenario):
                result, calls = self.run_loop(scenario)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("park/backup failed", result.stderr)
                self.assertIn(scenario.split("-")[0] + "-probe-failed", result.stderr)
                self.assertEqual([c[2][1] for c in calls if c[0] == "fid"][-2:], ["park", "backup"])

    def test_initial_heartbeat_precedes_agent(self):
        result, calls = self.run_loop("initial-heartbeat")
        names = [c[2][1] if c[0] == "fid" else c[0] for c in calls]
        self.assertIn("heartbeat", names)
        self.assertIn("agent", names)
        self.assertLess(names.index("heartbeat"), names.index("agent"), calls)


if __name__ == "__main__":
    unittest.main()
