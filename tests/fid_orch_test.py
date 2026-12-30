#!/usr/bin/env python3
"""Scratch-repository tests for fid-orch.py, with gh and fid on a stub PATH."""
import contextlib
import copy
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock


SCRIPT = Path(__file__).resolve().parents[1] / "skills/orchestrate/scripts/fid-orch.py"
sys.dont_write_bytecode = True
SPEC = importlib.util.spec_from_file_location("fid_orch", SCRIPT)
orch = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = orch
SPEC.loader.exec_module(orch)

STUB = r'''
import json, os, pathlib, sqlite3, sys
root = pathlib.Path(os.environ['ORCH_TEST_DIR'])
data = json.loads((root / 'fixture.json').read_text())
args = sys.argv[1:]
name = pathlib.Path(sys.argv[0]).name
with (root / 'calls').open('a') as log:
    log.write(json.dumps([name, os.getcwd(), args]) + '\n')

def output(value):
    print(json.dumps(value))

if name == 'fid':
    if args[0] == 'sql':
        assert len(args) == 2 and args[1].startswith('SELECT '), args
        if data.get('sql_fail'):
            sys.exit(1)
        # Real SQL against a read-only scratch projection. No verdict or
        # reason may be selected from the judge's raw record.
        if 'review_rounds' in args[1]:
            assert "IN ('primary','separate')" in args[1], args
        conn = sqlite3.connect((root / 'repo/.git/fid/ledger').as_uri() + '?mode=ro', uri=True)
        try:
            conn.row_factory = sqlite3.Row
            output([dict(row) for row in conn.execute(args[1])])
        finally:
            conn.close()
    elif args[0] == 'show':
        assert args == ['show', 'TASK-1', '--json'], args
        show = data['show']
        if not os.environ.get('ORCH_TEST_EXECUTE_LINE'):
            assert pathlib.Path.cwd() == root / 'build', (pathlib.Path.cwd(), root)
        else:
            show = data.get('after_approval', show)
        output({'ok': True, 'result': show})
    elif args == ['status', '--json']:
        output({'ok': True, 'result': {'needs_you': data.get('needs', []), 'judge_call': 'PRIVATE-VERDICT'}})
    elif args[:2] == ['epic', 'approve'] and os.environ.get('ORCH_TEST_EXECUTE_LINE'):
        assert args[2:] == ['EPIC-1', '--actor', 'human:reader', '--reason', 'Updated plan'], args
        print('approved epic in stub')
    elif args[0] == 'approve' and os.environ.get('ORCH_TEST_EXECUTE_LINE'):
        assert args[1:4] == ['TASK-1', '--actor', 'human:reader'], args
        assert args[4:] == ['--reason', "Reviewer's evidence; CI passed"], args
        print(data.get('receipt', '✓ Approved TASK-1 · decision PDN-abcdef'))
        sys.exit(data.get('approval_exit', 0))
    else:
        raise AssertionError(args)
elif name == 'gh':
    if args[0] != 'api':
        assert args[args.index('--repo')+1] == 'example/project', args
    if args[:2] == ['pr', 'view']:
        assert args[2] in ('7', data['pr']['url']), args
        if '--jq' in args:
            assert os.environ.get('ORCH_TEST_EXECUTE_LINE'), args
            pr = data.get('after_approval_pr', data['pr'])
            expression = args[args.index('--jq')+1]
            if expression == '.state':
                print('MERGED' if (root / 'merged').exists() and data.get('confirm_merge', True) else pr['state'])
            else:
                assert expression == r'"\(.state) \(.headRefOid) \(.baseRefName) \(.isDraft)"', args
                print(pr['state'], pr['headRefOid'], pr['baseRefName'], str(pr['isDraft']).lower())
        else:
            output(data['pr'])
    elif args[:2] == ['pr', 'list']:
        assert '--state' in args and args[args.index('--state')+1] == 'open', args
        output([data['pr']] if data['pr']['state'] == 'OPEN' else [])
    elif args[:2] == ['run', 'list']:
        assert args[args.index('--branch')+1] == 'trunk', args
        if '--commit' in args:
            assert args[args.index('--commit')+1] == data['main'], args
        output(data['runs'])
    elif args[:2] == ['api', 'repos/example/project/branches/trunk']:
        output({'commit': {'sha': data['main']}})
    elif args[0] == 'api' and args[1].startswith('repos/example/project/compare/trunk...'):
        assert args[1].endswith(data['pr']['headRefOid']), args
        output({'behind_by': data['behind']})
    elif args == ['api', '--paginate', '--slurp', 'repos/example/project/pulls/7/files?per_page=100']:
        output([data['files']])
    elif args[:2] == ['pr', 'merge'] and os.environ.get('ORCH_TEST_EXECUTE_LINE'):
        assert args == ['pr', 'merge', '7', '--repo', 'example/project', '--merge', '--match-head-commit', data['pr']['headRefOid']], args
        (root / 'merged').touch()
        print('merged in stub')
    else:
        raise AssertionError(args)
'''


# CLI entry-point and generated-shell tests use the executable stubs on PATH.
# For large matrices and fast watcher polls call the very same stub code in
# this interpreter. The real git commands still run as subprocesses.
STUB_CODE = compile(STUB, "<gh/fid stub>", "exec")
REAL_RUN = subprocess.run


def run_stub(args, *, cwd=None, **kwargs):
    if args[0] not in ("gh", "fid"):
        return REAL_RUN(args, cwd=cwd, **kwargs)
    previous = Path.cwd()
    if cwd is not None:
        os.chdir(cwd)
    stdout, stderr = io.StringIO(), io.StringIO()
    status = 0
    try:
        with mock.patch.object(sys, "argv", list(args)), contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            try:
                exec(STUB_CODE, {"__name__": "__main__"})
            except SystemExit as error:
                status = error.code or 0
    finally:
        os.chdir(previous)
    return subprocess.CompletedProcess(args, status, stdout.getvalue(), stderr.getvalue())


class OrchTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="jig-orch-")
        self.addCleanup(self.temp.cleanup)
        self.scratch = Path(self.temp.name).resolve()
        self.assertNotIn(os.pathsep, str(self.scratch))
        self.repo = self.scratch / "repo"
        self.build = self.scratch / "build"
        self.bin = self.scratch / "bin"
        self.bin.mkdir()
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "ORCH_"))}
        self.env.update(HOME=str(self.scratch / "home"), XDG_CONFIG_HOME=str(self.scratch / "config"),
                        GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull,
                        ORCH_TEST_DIR=str(self.scratch), PATH=str(self.bin) + os.pathsep + os.environ["PATH"],
                        ORCH_POLL="0", ORCH_WAIT="6", ORCH_APPROVAL_WAIT="0", ORCH_ALLOWANCE_WAIT="0",
                        COLUMNS="120", LINES="24")
        real_git = shutil.which("git")
        self.assertIsNotNone(real_git)
        git_wrapper = self.bin / "git"
        git_wrapper.write_text(f'#!/bin/sh\nGIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_SYSTEM=/dev/null GIT_ALLOW_PROTOCOL=file exec "{real_git}" "$@"\n')
        git_wrapper.chmod(0o755)
        for name in ("gh", "fid"):
            stub = self.bin / name
            stub.write_text(f"#!{sys.executable}\n" + STUB)
            stub.chmod(0o755)
            self.assertEqual(shutil.which(name, path=self.env["PATH"]), str(stub))
        self.git("init", "-q", "-b", "trunk", str(self.repo), cwd=self.scratch)
        self.git("config", "user.name", "test")
        self.git("config", "user.email", "test@invalid")
        self.git("config", "commit.gpgsign", "false")
        self.git("config", "core.hooksPath", str(self.scratch / "no-hooks"))
        (self.repo / ".gitignore").write_text(".orchestration/\n")
        self.git("add", ".gitignore")
        self.git("commit", "-qm", "base")
        self.main = self.git("rev-parse", "HEAD")
        self.git("remote", "add", "origin", "https://github.com/example/project.git")
        self.git("update-ref", "refs/remotes/origin/trunk", self.main)
        self.git("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/trunk")
        self.git("worktree", "add", "-qb", "task", str(self.build), self.main)
        (self.build / "change").write_text("change")
        self.git("add", "change", cwd=self.build)
        self.git("commit", "-qm", "change", cwd=self.build)
        self.head = self.git("rev-parse", "HEAD", cwd=self.build)
        self.directory = self.repo / ".orchestration"
        self.directory.mkdir()
        self.configure(person="reader", memory_mib=0, disk_free_mib={})
        ledger = self.repo / ".git/fid"
        ledger.mkdir()
        self.db = ledger / "ledger"
        self.sql("""CREATE TABLE issues(id TEXT, parent_id TEXT, lane TEXT, status TEXT, workflow_id TEXT);
            CREATE TABLE workflow_states(workflow_id TEXT, state TEXT, category TEXT);
            CREATE TABLE handoffs(id TEXT, task_id TEXT, record_json TEXT);
            CREATE TABLE review_rounds(id TEXT, task_id TEXT, handoff_id TEXT, record_json TEXT);
            CREATE TABLE person_decisions(id TEXT, kind TEXT, actor TEXT, subject_id TEXT, decided_at TEXT, binding_json TEXT);
            CREATE TABLE merge_holds(id TEXT, handoff_id TEXT);
            INSERT INTO issues VALUES ('TASK-1','EPIC-1','assured','in_review','task');
            INSERT INTO issues VALUES ('EPIC-1',NULL,NULL,'in_progress','epic');
            INSERT INTO workflow_states VALUES ('epic','in_progress','started');""")
        url = "https://github.com/example/project/pull/7"
        handoff = {"id": "HOF-1", "head": self.head, "pr": url}
        self.insert("INSERT INTO handoffs VALUES (?,?,?)", ("HOF-1", "TASK-1", json.dumps(handoff)))
        for stream, verdict in (("primary", "APPROVE"), ("separate", "APPROVE"), ("judge", "HOLD")):
            self.insert("INSERT INTO review_rounds VALUES (?,?,?,?)", (stream, "TASK-1", "HOF-1", json.dumps(
                {"stream": stream, "verdict": verdict, "findings": [], "reason": "PRIVATE-VERDICT"})))
        self.fixture = {
            "pr": {"number": 7, "title": "Change", "url": url, "state": "OPEN", "isDraft": False,
                   "headRefOid": self.head, "baseRefName": "trunk", "mergeStateStatus": "CLEAN",
                   "statusCheckRollup": [{"name": "quality", "status": "COMPLETED", "conclusion": "SUCCESS"}],
                   "body": "Evidence for the criterion."},
            "main": self.main, "behind": 0, "files": [{"filename": "change"}],
            "runs": [{"headSha": self.main, "status": "completed", "conclusion": "success", "event": "push"}],
            "show": {"issue": {"id": "TASK-1", "lane": "assured", "acceptance_criteria": [{"text": "Works"}]},
                     "handoff": handoff, "checks": [{"name": "unit", "required": True, "satisfied": True}],
                     "warnings": [], "merge_readiness": {"head": self.head, "missing": ["assured-lane", "judge-not-merge"],
                                                        "required_github_checks": ["quality"], "ready": False},
                     "judge_rounds": [{"handoff_id": "HOF-1", "current": True, "sealed": True,
                                       "verdict": "HOLD", "reason": "PRIVATE-VERDICT"}]},
            "needs": [{"kind": "approval", "subject": {"id": "TASK-1"}}],
        }
        self.write_fixture()

    def git(self, *args, cwd=None):
        return subprocess.check_output(["git", *args], cwd=cwd or self.repo, env=self.env, text=True,
                                       stderr=subprocess.STDOUT).strip()

    def sql(self, script):
        with contextlib.closing(sqlite3.connect(self.db)) as conn, conn:
            conn.executescript(script)

    def insert(self, query, row):
        with contextlib.closing(sqlite3.connect(self.db)) as conn, conn:
            conn.execute(query, row)

    def configure(self, **settings):
        (self.directory / "orch.json").write_text(json.dumps(settings))

    def write_fixture(self):
        (self.scratch / "fixture.json").write_text(json.dumps(self.fixture))

    def cli(self, *args, cwd=None, expected=0, external=False, report_state=True):
        self.write_fixture()
        if external:
            result = subprocess.run([sys.executable, "-I", str(SCRIPT), *args], env=self.env,
                                    cwd=cwd or self.repo, capture_output=True, text=True, timeout=20)
            output, status = result.stdout + result.stderr, result.returncode
        else:
            # Exercise main's argument parsing and real subprocess reads in
            # this interpreter, avoiding a Python startup per failing case.
            previous = Path.cwd()
            os.chdir(cwd or self.repo)
            output_stream = io.StringIO()
            report = contextlib.nullcontext() if report_state else mock.patch.object(orch, "state")
            try:
                with mock.patch.dict(os.environ, self.env, clear=True), mock.patch.object(sys, "argv", [str(SCRIPT), *args]), \
                     contextlib.redirect_stdout(output_stream), contextlib.redirect_stderr(output_stream), report, \
                     mock.patch.object(orch.subprocess, "run", side_effect=run_stub):
                    status = orch.main()
            finally:
                os.chdir(previous)
            output = output_stream.getvalue()
        self.assertEqual(status, expected, output)
        self.assertNotIn("PRIVATE-VERDICT", output)
        return output

    @property
    def line(self):
        return self.directory / "line-7.txt"

    def reject(self, message):
        output = self.cli("ready", "7", "--reason", "facts", expected=1)
        self.assertIn(message, output)
        self.assertNotIn("\nREADY for", output)
        self.assertFalse(self.line.exists())

    def test_ready_success_and_sealed_judge(self):
        output = self.cli("ready", "7", cwd=self.build)
        self.assertIn("READY for the person", output)
        self.assertIn("Works", output)
        self.assertIn("Evidence for the criterion.", output)
        self.assertNotIn("HOLD", output)
        # A different sealed call must produce byte-identical readiness.
        self.fixture["show"]["judge_rounds"][0]["verdict"] = "MERGE"
        self.fixture["show"]["merge_readiness"]["missing"].remove("judge-not-merge")
        self.assertEqual(output, self.cli("ready", "7", cwd=self.build))
        summary = self.cli("state")
        self.assertIn("trunk", summary)
        self.assertIn("READY for the person", summary)
        self.assertNotIn("HOLD", summary)
        self.assertLessEqual(len(summary.splitlines()), 24)

    def test_ready_refusals(self):
        original = copy.deepcopy(self.fixture)
        cases = [("pr", "state", "CLOSED", "PR is CLOSED"),
                 ("pr", "isDraft", True, "draft"),
                 ("pr", "baseRefName", "other", "expected trunk"),
                 ("pr", "mergeStateStatus", "UNKNOWN", "GitHub says UNKNOWN"),
                 ("pr", "headRefOid", "f" * 40, "handed-off version"),
                 ("pr", "statusCheckRollup", [], "CI not run"),
                 ("pr", "statusCheckRollup", [{"name": "quality", "status": "IN_PROGRESS"}], "CI running"),
                 ("pr", "statusCheckRollup", [{"name": "quality", "status": "COMPLETED", "conclusion": "FAILURE"}], "CI red"),
                 ("pr", "statusCheckRollup", [{"name": "different", "status": "COMPLETED", "conclusion": "SUCCESS"}], "GitHub check quality"),
                 ("show", "handoff", {**original["show"]["handoff"], "id": "HOF-new"}, "hand-off isn't current"),
                 ("show", "checks", [{"name": "unit", "required": True, "satisfied": False}], "fid check unit"),
                 ("show", "judge_rounds", [], "no judge round"),
                 ("show", "merge_readiness", {}, "did not report review readiness"),
                 ("show", "warnings", [{"kind": "checks-not-configured"}], "checks-not-configured")]
        for group, field, value, message in cases:
            with self.subTest(field=field, message=message):
                self.fixture = copy.deepcopy(original)
                self.fixture[group][field] = value
                self.reject(message)
        for missing in ("reviews-not-approved", "merge-held", "lane-changed", "base-not-current", "policy-unavailable"):
            with self.subTest(missing=missing):
                self.fixture = copy.deepcopy(original)
                self.fixture["show"]["merge_readiness"]["missing"].append(missing)
                self.reject("NOT READY")
        self.fixture = copy.deepcopy(original)
        self.fixture["behind"] = 1
        self.reject("behind trunk by 1")
        self.fixture["behind"] = 0
        self.git("worktree", "remove", str(self.build))
        self.reject("no worktree")
        self.sql("DELETE FROM handoffs")
        self.reject("no hand-off")

    def test_policy_supplied_by_fid(self):
        for lane, separate, reviews in (("routine", False, []), ("assured", False, ["primary"]),
                                         ("assured", True, ["primary", "separate"])):
            with self.subTest(lane=lane, separate=separate):
                self.sql("DELETE FROM review_rounds WHERE json_extract(record_json,'$.stream') != 'judge';"
                         f"UPDATE issues SET lane='{lane}' WHERE id='TASK-1'")
                for stream in reviews:
                    self.insert("INSERT INTO review_rounds VALUES (?,?,?,?)", (stream, "TASK-1", "HOF-1", json.dumps(
                        {"stream": stream, "verdict": "APPROVE", "findings": []})))
                self.fixture["show"]["issue"]["lane"] = lane
                self.fixture["show"]["no_separate_review"] = not separate
                self.assertIn("READY for the person", self.cli("ready", "7"))
                # A missing required review must block even in a Routine
                # project whose test-adequacy policy requires one this time.
                self.fixture["show"]["merge_readiness"]["missing"].append("reviews-not-approved")
                self.reject("required reviews")
                self.fixture["show"]["merge_readiness"]["missing"].remove("reviews-not-approved")
        self.configure(person="reader", judge=False, memory_mib=0, disk_free_mib={})
        self.fixture["show"]["judge_rounds"] = []
        self.sql("DELETE FROM review_rounds WHERE json_extract(record_json,'$.stream')='judge'")
        self.assertIn("READY for the person", self.cli("ready", "7", "--reason", "facts"))
        self.assertTrue(self.line.exists())

    def test_gated_line(self):
        reason = "Reviewer's evidence; CI passed"
        output = self.cli("ready", "7", "--reason", reason)
        self.assertIn("Saved", output)
        line = self.line.read_text()
        self.assertEqual(len(line.splitlines()), 1)
        subprocess.run(["sh", "-n", str(self.line)], check=True, env=self.env)
        revealed = copy.deepcopy(self.fixture["show"])
        revealed["judge_rounds"][0].update(sealed=False, verdict="MERGE")
        for problem in ("cancelled", "nonzero", "moved", "hold", "sealed", "person hold", "retargeted", "success", "judge present", "no judge"):
            with self.subTest(problem=problem):
                self.fixture.pop("receipt", None)
                self.fixture.pop("approval_exit", None)
                self.fixture.pop("after_approval_pr", None)
                self.fixture["after_approval"] = copy.deepcopy(revealed)
                if problem == "cancelled":
                    self.fixture["receipt"] = "Not approved"
                elif problem == "nonzero":
                    self.fixture["approval_exit"] = 1
                elif problem == "moved":
                    self.fixture["after_approval"]["handoff"]["id"] = "HOF-2"
                elif problem in ("hold", "sealed"):
                    self.fixture["after_approval"]["judge_rounds"][0].update(verdict="HOLD", sealed=problem == "sealed")
                elif problem == "person hold":
                    self.fixture["after_approval"]["merge_readiness"]["missing"].append("merge-held")
                elif problem == "retargeted":
                    self.fixture["after_approval_pr"] = {**self.fixture["pr"], "baseRefName": "other"}
                elif problem == "judge present":
                    self.configure(person="reader", judge=False, memory_mib=0, disk_free_mib={})
                    self.fixture["after_approval"]["judge_rounds"][0].update(verdict="HOLD", sealed=False)
                    self.cli("ready", "7", "--reason", reason)
                elif problem == "no judge":
                    self.configure(person="reader", judge=False, memory_mib=0, disk_free_mib={})
                    self.fixture["show"]["judge_rounds"] = []
                    self.fixture["after_approval"]["judge_rounds"] = []
                    self.cli("ready", "7", "--reason", reason)
                self.write_fixture()
                (self.scratch / "calls").write_text("")
                result = subprocess.run(["sh", str(self.line)], cwd=self.repo,
                                        env={**self.env, "ORCH_TEST_EXECUTE_LINE": "1"}, capture_output=True, text=True)
                success = problem in ("success", "no judge")
                self.assertEqual(result.returncode == 0, success, result.stdout + result.stderr)
                self.assertEqual('"merge", "7"' in (self.scratch / "calls").read_text(), success)
                if problem == "sealed":
                    self.assertNotIn("HOLD", result.stdout + result.stderr)

    def test_reason_and_plan_approval(self):
        for reason in ('$HOME', '`echo x`', 'a\nb', 'a"b', '!', '<file>', '\\', ' '):
            with self.subTest(reason=reason):
                self.assertIn("reason must", self.cli("ready", "7", "--reason", reason, expected=1))
                self.assertFalse(self.line.exists())
        binding = {"snapshot": {"documents": {"files": [{"path": "brief.md"}]},
                                "validations": [{"recipe": "recipe.md"}]}}
        self.insert("INSERT INTO person_decisions VALUES (?,?,?,?,?,?)", ("PDN-plan", "approve-epic", "human:reader", "EPIC-1",
                                                                           "2026-12-30T02:00:00Z", json.dumps(binding)))
        self.fixture["files"] = [{"filename": "new.md", "previous_filename": "brief.md"}, {"filename": "recipe.md"}]
        output = self.cli("ready", "7", "--reason", "facts", expected=1)
        self.assertIn("EPIC-1's plan approval covers", output)
        self.assertIn("--epic-reason", output)
        self.assertFalse(self.line.exists())
        self.cli("ready", "7", "--reason", "Reviewer's evidence; CI passed", "--epic-reason", "Updated plan")
        self.assertIn("fid epic approve EPIC-1 --actor human:reader --reason 'Updated plan'", self.line.read_text())
        self.assertIn("git fetch -q origin trunk", self.line.read_text())
        # Execute the complete line with a local bare origin and the same
        # gh/fid stubs. A merge request without confirmation must not renew
        # the plan approval. The git wrapper disallows every network protocol.
        remote = self.scratch / "local.git"
        self.git("init", "-q", "--bare", "-b", "trunk", str(remote), cwd=self.scratch)
        self.git("remote", "set-url", "origin", str(remote))
        self.git("push", "-q", "origin", "trunk")
        revealed = copy.deepcopy(self.fixture["show"])
        revealed["judge_rounds"][0].update(sealed=False, verdict="MERGE")
        self.fixture["after_approval"] = revealed
        for confirmed in (False, True):
            self.fixture["confirm_merge"] = confirmed
            self.write_fixture()
            calls = self.scratch / "calls"
            calls.write_text("")
            result = subprocess.run(["sh", str(self.line)], cwd=self.repo,
                                    env={**self.env, "ORCH_TEST_EXECUTE_LINE": "1"}, capture_output=True, text=True)
            self.assertEqual(result.returncode == 0, confirmed, result.stdout + result.stderr)
            self.assertEqual('"epic", "approve"' in calls.read_text(), confirmed)

    def test_read_only(self):
        def snapshot():
            return {(root, str(path.relative_to(root))): path.read_bytes() for root in (self.repo, self.build)
                    for path in root.rglob("*") if path.is_file() and ".orchestration" not in path.parts}
        before = snapshot()
        self.cli("state", external=True)
        self.cli("ready", "7", "--reason", "facts", external=True)
        self.cli("watch", "0.1", external=True)
        self.assertEqual(before, snapshot())
        for name, _, args in map(json.loads, (self.scratch / "calls").read_text().splitlines()):
            if name == "fid":
                self.assertIn(args[0], {"sql", "show", "status"})
            else:
                self.assertTrue(args[0] == "api" or args[:2] in (["pr", "view"], ["pr", "list"], ["run", "list"]))

    def decision(self, kind, subject="TASK-1", identifier="PDN-one", binding=None):
        self.insert("INSERT INTO person_decisions VALUES (?,?,?,?,?,?)", (identifier, kind, "human:reader", subject,
                    "2026-12-30T03:00:00Z", json.dumps(binding) if binding else None))

    @contextlib.contextmanager
    def watcher(self, readings):
        """Real project and subprocess stubs, deterministic /proc observations."""
        old = Path.cwd()
        os.chdir(self.repo)
        try:
            with mock.patch.dict(os.environ, self.env, clear=True), mock.patch.object(orch.subprocess, "run", side_effect=run_stub):
                project = orch.Project()
                with mock.patch.object(project, "loops", side_effect=readings), contextlib.redirect_stdout(io.StringIO()) as output:
                    yield orch.Watch(project), output
        finally:
            os.chdir(old)

    def test_watch_loop_grace_and_restart(self):
        log = self.scratch / "loop.log"
        log.write_text("new: TASK-1\nusage irrelevant\njudge HOLD PRIVATE-VERDICT\n")
        loop = {str(self.build): {"epic": "EPIC-1", "log": str(log), "pid": 1234}}
        driver = {str(self.build): {"epic": "EPIC-1", "driver": 1235}}
        with self.watcher([loop, {}, {}, loop, driver]) as (watch, _):
            for _ in range(5):
                watch.poll_once()
            self.assertEqual(watch.data["events"], [])
            self.assertEqual(watch.data["busy"][str(self.build)]["absent"], 0)
        self.fixture["pr"]["statusCheckRollup"][0].update(status="IN_PROGRESS", conclusion=None)
        self.write_fixture()
        with self.watcher([{}, {}, {}]) as (watch, _):
            for _ in range(3):
                watch.poll_once()
            self.assertEqual(watch.data["events"], [])
        self.fixture["pr"]["statusCheckRollup"][0].update(status="COMPLETED", conclusion="FAILURE")
        self.write_fixture()
        with self.watcher([{}, {}]) as (watch, output):
            watch.run(1)
            self.assertIn("loop ended", output.getvalue())
            self.assertIn("new: TASK-1", output.getvalue())
            self.assertNotIn("PRIVATE-VERDICT", output.getvalue())
        with self.watcher([{}]) as (watch, _):
            self.assertEqual(watch.data["events"], [])
            self.assertEqual(watch.data["busy"], {})

    def test_watch_approved_merge_and_ci(self):
        self.env["ORCH_APPROVAL_WAIT"] = "300"
        with self.watcher([{}]) as (watch, _):
            watch.poll_once()
        self.decision("approve", binding={"handoff_id": "HOF-1"})
        self.fixture["pr"].update(state="MERGED", mergeCommit={"oid": self.main})
        self.fixture["runs"][0].update(status="in_progress", conclusion="")
        self.write_fixture()
        with self.watcher([{}]) as (watch, _):
            watch.poll_once()
            self.assertEqual(watch.data["events"], [])
            self.assertIn("TASK-1", watch.data["approved"])
        self.fixture["runs"][0].update(status="completed", conclusion="success")
        self.write_fixture()
        with self.watcher([{}, {}]) as (watch, output):
            watch.run(1)
            self.assertIn("approved and merged", output.getvalue())
            self.assertIn("trunk CI: success", output.getvalue())
            self.assertNotIn("HOLD", output.getvalue())
            self.assertEqual(watch.data["approved"], {})

    def test_watch_decisions_and_resource_warnings(self):
        self.env["ORCH_WAIT"] = "1"
        self.cli("watch", "1", report_state=False)
        self.decision("answer", identifier="PDN-answer")
        self.decision("accept", identifier="PDN-accept")
        output = self.cli("watch", "1", report_state=False)
        self.assertIn("decision answer", output)
        self.assertIn("decision accept", output)
        self.assertNotIn("decision accept", self.cli("watch", "1", report_state=False))
        self.decision("rework-allowance", identifier="PDN-rework")
        self.assertIn("no loop has picked it up", self.cli("watch", "1", report_state=False))
        self.decision("approve", identifier="PDN-approve", binding={"handoff_id": "HOF-1"})
        self.assertIn("not merged", self.cli("watch", "1", report_state=False))
        self.sql("INSERT INTO merge_holds VALUES ('HLD-one','HOF-1')")
        self.assertIn("person placed a merge hold", self.cli("watch", "1", report_state=False))
        self.env["ORCH_WAIT"] = "6"
        self.configure(person="reader", memory_mib=10**12, disk_free_mib={str(self.scratch): 10**12})
        output = self.cli("watch", "1", report_state=False)
        self.assertIn("LOW MEMORY", output)
        self.assertIn("LOW DISK", output)
        self.fixture["sql_fail"] = True
        self.configure(person="reader", memory_mib=0, disk_free_mib={})
        self.assertIn("can't read the ledger", self.cli("watch", "1"))

    def test_ignore(self):
        self.configure(person="reader", ignore=["TASK-1"], memory_mib=0, disk_free_mib={})
        self.assertNotIn("TASK-1", self.cli("state"))
        self.env["ORCH_WAIT"] = "1"
        self.cli("watch", "1")
        self.decision("accept")
        self.assertIn("nothing needed you", self.cli("watch", "1"))

    def test_watch_delivers_persisted_event(self):
        with self.watcher([{}]) as (watch, _):
            watch.poll_once()
        self.decision("accept")
        with self.watcher([{}]) as (watch, _):
            watch.poll_once()  # interrupted after save, before printing
            self.assertTrue(watch.data["events"])
        output = self.cli("watch", "1")
        self.assertIn("decision accept", output)
        self.assertNotIn("decision accept", self.cli("watch", "1", report_state=False))
        self.assertIn("decision accept", self.cli("state"))

    def test_real_process_discovery(self):
        loop = self.repo / "loops/loop.py"
        loop.parent.mkdir()
        loop.write_text('import sys\nprint("new: TASK-1", flush=True)\nsys.stdin.read()\n')
        driver = self.scratch / "fid-loop.sh"
        driver.write_text('echo waiting\nread answer\n')
        log = self.scratch / "actual-loop.log"
        with log.open("w") as output, subprocess.Popen([sys.executable, str(loop)], cwd=self.build,
                stdin=subprocess.PIPE, stdout=output, env={**self.env, "LOOP_EPIC": "EPIC-1"}) as worker, \
                subprocess.Popen(["sh", str(driver), "--when-approved", "--at", self.head, str(self.build), "EPIC-1"],
                                 cwd=self.repo, stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=self.env) as wrapper:
            try:
                self.assertEqual(wrapper.stdout.readline(), b"waiting\n")
                deadline = time.monotonic() + 5
                while not log.read_text() and time.monotonic() < deadline:
                    time.sleep(0.01)
                with self.watcher([]) as (watch, _):
                    found = orch.Project.loops(watch.project)
                self.assertEqual(found[str(self.build)]["pid"], worker.pid)
                self.assertEqual(found[str(self.build)]["driver"], wrapper.pid)
                self.assertEqual(found[str(self.build)]["epic"], "EPIC-1")
                self.assertEqual(orch.last_log(found[str(self.build)])[0], "new: TASK-1")
            finally:
                worker.stdin.close()
                wrapper.stdin.close()
                worker.wait(timeout=5)
                wrapper.wait(timeout=5)


if __name__ == "__main__":
    unittest.main(verbosity=2)
