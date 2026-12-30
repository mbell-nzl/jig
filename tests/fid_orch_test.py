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
            output(data.get('after_approval_pr', data['pr']) if os.environ.get('ORCH_TEST_EXECUTE_LINE') else data['pr'])
    elif args[:2] == ['pr', 'list']:
        assert '--state' in args and args[args.index('--state')+1] == 'open', args
        output([pr for pr in [data['pr'], *data.get('other_prs', [])] if pr['state'] == 'OPEN'])
    elif args[:2] == ['run', 'list']:
        assert args[args.index('--branch')+1] == 'trunk', args
        commit = args[args.index('--commit')+1] if '--commit' in args else None
        output([run for run in data['runs'] if not commit or run['headSha'] == commit])
    elif args[:2] == ['api', 'repos/example/project/branches/trunk']:
        output({'commit': {'sha': data['main']}})
    elif args[0] == 'api' and args[1].startswith('repos/example/project/compare/trunk...'):
        pr = data.get('after_approval_pr', data['pr']) if os.environ.get('ORCH_TEST_EXECUTE_LINE') else data['pr']
        assert args[1].endswith(pr['headRefOid']), args
        output({'behind_by': data['behind']})
    elif args == ['api', '--paginate', '--slurp', f"repos/example/project/commits/{data['pr']['headRefOid']}/check-runs?filter=all&per_page=100"]:
        output([{'check_runs': data['check_runs']}])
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
        git_wrapper.write_text(f'''#!/bin/sh
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_SYSTEM=/dev/null GIT_ALLOW_PROTOCOL=file
if [ "$1" = fetch ] && [ -d "$ORCH_TEST_DIR/local.git" ]; then
    exec "{real_git}" -c "url.$ORCH_TEST_DIR/local.git.insteadOf=https://github.com/example/project.git" "$@"
fi
exec "{real_git}" "$@"
''')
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
            CREATE TABLE holds(id TEXT, task_id TEXT, since TEXT, replaces_hold_id TEXT, rework_at TEXT);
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
            "show": {"issue": {"id": "TASK-1", "lane": "assured", "status": "in_review", "acceptance_criteria": [{"text": "Works"}]},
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

    def execute_line(self, success):
        self.write_fixture()
        calls = self.scratch / "calls"
        calls.write_text("")
        result = subprocess.run(["sh", str(self.line)], cwd=self.scratch,
                                env={**self.env, "ORCH_TEST_EXECUTE_LINE": "1"}, capture_output=True, text=True, timeout=20)
        output = result.stdout + result.stderr
        self.assertEqual(result.returncode == 0, success, output)
        self.assertEqual('"merge", "7"' in calls.read_text(), success, output)
        self.assertNotIn("PRIVATE-VERDICT", output)
        return output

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
                 ("pr", "statusCheckRollup", original["pr"]["statusCheckRollup"] + [{"name": "extra", "status": "COMPLETED", "conclusion": "FAILURE"}], "CI red"),
                 ("pr", "statusCheckRollup", original["pr"]["statusCheckRollup"] + [{"name": "extra", "status": "IN_PROGRESS"}], "CI running"),
                 ("show", "handoff", {**original["show"]["handoff"], "id": "HOF-new"}, "hand-off isn't current"),
                 ("show", "checks", [{"name": "unit", "required": True, "satisfied": False}], "fid check unit"),
                 ("show", "checks", None, "did not report checks"),
                 ("show", "judge_rounds", [], "no judge round"),
                 ("show", "merge_readiness", {}, "did not report review readiness"),
                 ("show", "merge_readiness", {**original["show"]["merge_readiness"], "head": "f" * 40}, "did not report review readiness"),
                 ("show", "merge_readiness", {**original["show"]["merge_readiness"], "missing": None}, "did not report review readiness"),
                 ("show", "merge_readiness", {**original["show"]["merge_readiness"], "required_github_checks": None}, "did not report review readiness"),
                 ("show", "warnings", [{"kind": "checks-not-configured"}], "checks-not-configured")]
        for group, field, value, message in cases:
            with self.subTest(field=field, message=message):
                self.fixture = copy.deepcopy(original)
                self.fixture[group][field] = value
                self.reject(message)
        for missing in ("reviews-not-approved", "merge-held", "lane-changed", "base-not-current", "policy-unavailable", "epic-run-target"):
            with self.subTest(missing=missing):
                self.fixture = copy.deepcopy(original)
                self.fixture["show"]["merge_readiness"]["missing"].append(missing)
                self.reject("NOT READY")
        self.fixture = copy.deepcopy(original)
        real_read = orch.read
        def moved(*args, cwd=None):
            if args == ("git", "rev-parse", "HEAD") and cwd == str(self.build):
                return self.main
            return real_read(*args, cwd=cwd)
        with mock.patch.object(orch, "read", side_effect=moved):
            self.reject("worktree HEAD moved")
        self.fixture["behind"] = 1
        self.reject("behind trunk by 1")
        self.fixture["behind"] = 0
        self.git("worktree", "remove", str(self.build))
        self.reject("no worktree")
        self.sql("DELETE FROM handoffs")
        self.reject("no hand-off")

    def test_ready_identity(self):
        url = "https://github.com/example/other/pull/7"
        self.fixture["pr"]["url"] = url
        handoff = self.fixture["show"]["handoff"]
        handoff["pr"] = url
        self.insert("INSERT INTO handoffs VALUES (?,?,?)", ("HOF-1", "TASK-1", json.dumps(handoff)))
        self.reject("PR identity doesn't match")

    def test_repeated_checks(self):
        earlier = {"name": "quality", "status": "completed", "conclusion": "failure",
                   "completed_at": "2026-12-30T02:00:00Z", "id": 20}
        later = {**earlier, "conclusion": "success", "completed_at": "2026-12-30T02:01:00Z", "id": 10}
        for tie in (False, True):
            if tie:
                later.update(completed_at=earlier["completed_at"], id=21)
            for latest_result in ("success", "failure", "skipped"):
                earlier["conclusion"] = "failure" if latest_result == "success" else "success"
                later["conclusion"] = latest_result
                for runs in ([earlier, later], [later, earlier]):
                    with self.subTest(tie=tie, latest=latest_result, order=[r["id"] for r in runs]):
                        self.fixture["check_runs"] = runs
                        self.fixture["pr"]["statusCheckRollup"] = [
                            {"name": r["name"], "status": "COMPLETED", "conclusion": r["conclusion"].upper(),
                             "completedAt": r["completed_at"]} for r in runs]
                        if latest_result == "success":
                            self.assertIn("READY for the person", self.cli("ready", "7"))
                        else:
                            self.reject("GitHub check quality not successful")

    def test_repeated_checks_pending_rest_only(self):
        completed = {"name": "quality", "status": "completed", "conclusion": "success",
                     "completed_at": "2026-12-30T02:00:00Z", "id": 20}
        self.fixture["check_runs"] = [completed, {**completed, "id": 21}]
        self.fixture["pr"]["statusCheckRollup"] *= 2
        self.cli("ready", "7", "--reason", "Reviewer's evidence; CI passed")
        self.fixture["show"]["judge_rounds"][0].update(sealed=False, verdict="MERGE")
        for status in ("queued", "in_progress"):
            with self.subTest(status=status):
                self.fixture["check_runs"] = [*self.fixture["check_runs"][:2],
                                              {**completed, "id": 22, "status": status, "completed_at": None, "conclusion": None}]
                self.assertIn("CI running", self.cli("ready", "7", expected=1))
                self.assertIn("CI running", self.execute_line(False))

    def test_mixed_checks_rest(self):
        completed = {"name": "quality", "status": "completed", "conclusion": "success",
                     "completed_at": "2026-12-30T02:00:00Z", "id": 20}
        lint = {**completed, "name": "lint", "id": 30}
        self.fixture["pr"]["statusCheckRollup"] *= 2
        self.fixture["pr"]["statusCheckRollup"] += [
            {"name": "lint", "status": "COMPLETED", "conclusion": "SUCCESS"},
            {"context": "legacy", "state": "SUCCESS"}]
        self.fixture["show"]["merge_readiness"]["required_github_checks"] += ["lint", "legacy"]
        self.fixture["check_runs"] = [completed, {**completed, "id": 21}, lint]
        self.cli("ready", "7", "--reason", "Reviewer's evidence; CI passed")
        self.fixture["show"]["judge_rounds"][0].update(sealed=False, verdict="MERGE")
        self.execute_line(True)
        loop = {str(self.build): {"epic": "EPIC-1", "pid": 123}}
        with self.watcher([loop]) as (watch, _):
            watch.poll_once()
        rerun = {**lint, "id": 31, "status": "queued", "completed_at": None, "conclusion": None}
        self.fixture["check_runs"].append(rerun)
        self.assertIn("CI running", self.cli("ready", "7", expected=1))
        self.assertIn("CI running", self.execute_line(False))
        with self.watcher([{}, {}, {}]) as (watch, _):
            for _ in range(3):
                watch.poll_once()
            self.assertEqual(watch.data["events"], [])
        rerun.update(status="completed", conclusion="failure", completed_at="2026-12-30T02:01:00Z")
        self.assertIn("CI red: lint", self.cli("ready", "7", expected=1))
        self.assertIn("CI red: lint", self.execute_line(False))
        with self.watcher([{}, {}]) as (watch, output):
            watch.run(1)
            self.assertIn("loop ended", output.getvalue())
            self.assertIn("CI red", output.getvalue())
        # Even a name entirely absent from the rollup counts when REST is read.
        self.fixture["check_runs"][-1] = {**rerun, "name": "extra"}
        self.assertIn("CI red: extra", self.cli("ready", "7", expected=1))
        self.assertIn("CI red: extra", self.execute_line(False))
        # A different REST name cannot resolve the repeated rollup name.
        self.fixture["check_runs"] = [lint]
        self.assertIn("couldn't resolve repeated GitHub checks", self.cli("ready", "7", expected=1))
        self.assertIn("couldn't resolve repeated GitHub checks", self.execute_line(False))

    def test_rework_status_and_compact_state(self):
        original = copy.deepcopy(self.fixture)
        for index in range(3):
            self.insert("INSERT INTO review_rounds VALUES (?,?,?,?)",
                        (f"RND-{index}", "TASK-1", "HOF-1", json.dumps({"stream": "primary", "verdict": "CHANGES"})))
        del self.fixture["show"]["merge_readiness"]
        self.fixture["show"]["issue"]["status"] = "in_progress"
        self.sql("UPDATE issues SET status='in_progress' WHERE id='TASK-1'")
        self.fixture["pr"]["statusCheckRollup"][0].update(conclusion="FAILURE")
        self.fixture["pr"].update(isDraft=True, mergeStateStatus="BLOCKED")
        self.fixture["behind"] = 1
        self.fixture["show"]["checks"][0]["satisfied"] = False
        ready = self.cli("ready", "7", expected=1)
        self.assertIn("changes asked for (3x)", ready)
        self.assertIn("sent back 3x in all", ready)
        self.assertNotIn("did not report review readiness", ready)
        log = self.scratch / "loop.log"
        log.write_text("rework: TASK-1 (/long/path/" + "x" * 200 + ")\n")
        with mock.patch.object(orch.Project, "loops", return_value={str(self.build): {"epic": "EPIC-1", "log": str(log)}}):
            summary = self.cli("state")
        self.assertIn("rework: TASK-1", summary)
        self.assertNotIn("/long/path/", summary)
        self.assertIn("#7 TASK-1 (sent back 3x in all) not ready: changes asked for (3x), in_progress", summary)
        self.env["COLUMNS"] = "160"
        self.assertIn("fid unit missing", self.cli("state"))
        self.env["COLUMNS"] = "120"
        # The same review history on an earlier hand-off is no longer a
        # reason why the current PR is in progress.
        self.fixture["show"]["handoff"]["id"] = "HOF-2"
        self.insert("INSERT INTO handoffs VALUES (?,?,?)",
                    ("HOF-2", "TASK-1", json.dumps(self.fixture["show"]["handoff"])))
        ready = self.cli("ready", "7", expected=1)
        self.assertIn("task status is in_progress", ready)
        self.assertNotIn("changes asked for", ready)
        self.assertIn("sent back 3x in all", ready)
        summary = self.cli("state")
        self.assertIn("#7 TASK-1 (sent back 3x in all) not ready: in_progress", summary)
        self.assertNotIn("changes asked for", summary)
        # History is also visible when a fresh hand-off is ready.
        rework = self.fixture
        self.fixture = original
        self.fixture["show"]["handoff"]["id"] = "HOF-2"
        self.fixture["show"]["judge_rounds"][0]["handoff_id"] = "HOF-2"
        self.sql("UPDATE issues SET status='in_review' WHERE id='TASK-1'")
        ready = self.cli("ready", "7")
        self.assertIn("READY for the person", ready)
        self.assertIn("sent back 3x in all", ready)
        self.assertIn("#7 TASK-1 (sent back 3x in all) READY for the person", self.cli("state"))
        self.fixture = rework
        self.sql("UPDATE issues SET status='in_progress' WHERE id='TASK-1'")
        self.insert("INSERT INTO review_rounds VALUES (?,?,?,?)",
                    ("RND-new", "TASK-1", "HOF-2", json.dumps({"stream": "separate", "verdict": "CHANGES"})))
        ready = self.cli("ready", "7", expected=1)
        self.assertIn("changes asked for (1x)", ready)
        self.assertIn("sent back 4x in all", ready)
        self.assertIn("#7 TASK-1 (sent back 4x in all) not ready: changes asked for (1x)", self.cli("state"))
        # The current hand-off can also move to a different PR, leaving the
        # old PR open with historical review rounds.
        self.sql("DELETE FROM handoffs WHERE id='HOF-2'")
        self.fixture["show"]["handoff"]["pr"] = "https://github.com/example/project/pull/8"
        self.insert("INSERT INTO handoffs VALUES (?,?,?)", ("HOF-2", "TASK-1", json.dumps(self.fixture["show"]["handoff"])))
        ready = self.cli("ready", "7", expected=1)
        self.assertIn("hand-off isn't current", ready)
        self.assertNotIn("changes asked for", ready)
        self.assertIn("sent back 4x in all", ready)
        self.sql("UPDATE issues SET status='done' WHERE id='TASK-1'")
        self.fixture["show"]["issue"]["status"] = "done"
        ready = self.cli("ready", "7", expected=1)
        self.assertIn("task status is done", ready)
        self.assertIn("sent back 4x in all", ready)
        self.assertIn("#7 TASK-1 (sent back 4x in all) not ready: done", self.cli("state"))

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
        for problem in ("cancelled", "nonzero", "trailing text", "extra line", "moved", "hold", "sealed", "sealed merge",
                        "no verdict", "person hold", "retargeted", "success", "judge present", "judge disappeared", "no judge", "new judge"):
            with self.subTest(problem=problem):
                self.fixture.pop("receipt", None)
                self.fixture.pop("approval_exit", None)
                self.fixture.pop("after_approval_pr", None)
                self.fixture["after_approval"] = copy.deepcopy(revealed)
                if problem == "cancelled":
                    self.fixture["receipt"] = "Not approved"
                elif problem == "nonzero":
                    self.fixture["approval_exit"] = 1
                elif problem == "trailing text":
                    self.fixture["receipt"] = "✓ Approved TASK-1 · decision PDN-abcdef trailing"
                elif problem == "extra line":
                    self.fixture["receipt"] = "✓ Approved TASK-1 · decision PDN-abcdef\nNot approved"
                elif problem == "moved":
                    self.fixture["after_approval"]["handoff"]["id"] = "HOF-2"
                elif problem in ("hold", "sealed", "sealed merge", "no verdict"):
                    self.fixture["after_approval"]["judge_rounds"][0].update(
                        verdict={"hold": "HOLD", "sealed": "HOLD", "sealed merge": "MERGE", "no verdict": None}[problem],
                        sealed=problem.startswith("sealed"))
                elif problem == "person hold":
                    self.fixture["after_approval"]["merge_readiness"]["missing"].append("merge-held")
                elif problem == "retargeted":
                    self.fixture["after_approval_pr"] = {**self.fixture["pr"], "baseRefName": "other"}
                elif problem == "judge present":
                    self.configure(person="reader", judge=False, memory_mib=0, disk_free_mib={})
                    self.fixture["after_approval"]["judge_rounds"][0].update(verdict="HOLD", sealed=False)
                    self.cli("ready", "7", "--reason", reason)
                elif problem == "judge disappeared":
                    # The saved report required a judge, even if the project's
                    # local setting and recorded judge both change afterwards.
                    self.fixture["after_approval"]["judge_rounds"] = []
                elif problem in ("no judge", "new judge"):
                    self.configure(person="reader", judge=False, memory_mib=0, disk_free_mib={})
                    self.fixture["show"]["judge_rounds"] = []
                    if problem == "no judge":
                        self.fixture["after_approval"]["judge_rounds"] = []
                    else:
                        self.fixture["after_approval"]["judge_rounds"][0].update(verdict="HOLD", sealed=False)
                    self.cli("ready", "7", "--reason", reason)
                success = problem in ("success", "no judge")
                result = self.execute_line(success)
                if problem.startswith("sealed"):
                    self.assertNotIn("HOLD", result)
                    self.assertNotIn("MERGE", result)
                    self.assertIn("no revealed call", result)
                if problem in ("hold", "judge present", "new judge"):
                    self.assertIn("merge judge says HOLD", result)
                if problem in ("success", "no judge", "new judge", "sealed", "sealed merge", "hold"):
                    calls = [args for name, _, args in map(json.loads, (self.scratch / "calls").read_text().splitlines())
                             if name == "fid" and args[0] == "show"]
                    self.assertEqual(len(calls), 1)

    def test_saved_line_carried_judge(self):
        self.configure(person="reader", judge=False, memory_mib=0, disk_free_mib={})
        self.fixture["show"]["judge_rounds"] = []
        self.cli("ready", "7", "--reason", "Reviewer's evidence; CI passed")
        self.assertNotIn("--require-judge", self.line.read_text())
        self.fixture["after_approval"] = copy.deepcopy(self.fixture["show"])
        round_ = {"handoff_id": "HOF-earlier", "current": True, "sealed": False, "verdict": "HOLD"}
        self.fixture["after_approval"]["judge_rounds"] = [round_]
        self.assertIn("merge judge says HOLD", self.execute_line(False))
        round_["current"] = False
        self.execute_line(True)

    def test_saved_line_rechecks_readiness(self):
        self.cli("ready", "7", "--reason", "Reviewer's evidence; CI passed")
        original = copy.deepcopy(self.fixture)
        original["show"]["judge_rounds"][0].update(sealed=False, verdict="MERGE")
        for change, message in (
                ({"behind": 1}, "behind trunk"),
                ({"pr": {"isDraft": True}}, "draft"),
                ({"pr": {"state": "CLOSED"}}, "PR is CLOSED"),
                ({"pr": {"mergeStateStatus": "DIRTY"}}, "GitHub says DIRTY"),
                ({"pr": {"statusCheckRollup": [{"name": "quality", "status": "COMPLETED", "conclusion": "FAILURE"}]}}, "CI red"),
                ({"pr": {"statusCheckRollup": [{"name": "quality", "status": "IN_PROGRESS"}]}}, "CI running"),
                ({"pr": {"statusCheckRollup": [{"name": "different", "status": "COMPLETED", "conclusion": "SUCCESS"}]}}, "GitHub check quality"),
                ({"show": {"checks": [{"name": "unit", "required": True, "satisfied": False}]}}, "fid check unit"),
                ({"show": {"merge_readiness": {**original["show"]["merge_readiness"], "required_github_checks": ["new"]}}}, "GitHub check new"),
                ({"show": {"warnings": [{"kind": "checks-not-configured"}]}}, "checks-not-configured"),
                ({"pr": {"headRefOid": "f" * 40}}, "PR or hand-off moved")):
            with self.subTest(message=message):
                self.fixture = copy.deepcopy(original)
                for group, value in change.items():
                    if group in ("pr", "show"):
                        self.fixture[group].update(value)
                    else:
                        self.fixture[group] = value
                self.assertIn(message, self.execute_line(False))
        self.fixture = copy.deepcopy(original)
        self.git("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/other")
        self.assertIn("default branch changed", self.execute_line(False))
        self.git("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/trunk")
        # Another registered worktree at the reviewed head cannot rescue the
        # saved command's worktree after it has moved.
        self.git("worktree", "add", "--detach", str(self.scratch / "other"), self.head)
        self.git("checkout", "--detach", self.main, cwd=self.build)
        self.assertIn("no worktree", self.execute_line(False))
        self.git("checkout", "task", cwd=self.build)
        self.sql("UPDATE issues SET status='in_progress' WHERE id='TASK-1'")
        self.assertIn("task status is in_progress", self.execute_line(False))
        self.sql("UPDATE issues SET status='in_review' WHERE id='TASK-1'")
        self.insert("INSERT INTO handoffs VALUES (?,?,?)",
                    ("HOF-new", "TASK-1", json.dumps({**original["show"]["handoff"], "id": "HOF-new"})))
        self.assertIn("PR or hand-off moved", self.execute_line(False))

    def plan_binding(self, identifier="PDN-plan"):
        binding = {"snapshot": {"documents": {"files": [{"path": "./docs/../brief.md"}]},
                                "validations": [{"recipe": "docs//./recipe.md", "verifier": "human"},
                                                {"recipe": "docs/agent.md", "verifier": "agent"}]}}
        self.decision("approve-epic", "EPIC-1", identifier, binding)

    def test_reason_and_plan_approval(self):
        for reason in ('$HOME', '`echo x`', 'a\nb', 'a"b', '!', '<file>', '\\', ' '):
            with self.subTest(reason=reason):
                self.assertIn("reason must", self.cli("ready", "7", "--reason", reason, expected=1))
                self.assertFalse(self.line.exists())
        self.plan_binding()
        self.fixture["files"] = [{"filename": "docs/agent.md"}]
        output = self.cli("ready", "7", "--reason", "facts")
        self.assertNotIn("plan approval covers", output)
        self.line.unlink()
        for files, covered in (([{"filename": "new.md", "previous_filename": "brief.md"}], "brief.md"),
                               ([{"filename": "brief.md", "previous_filename": "old.md"}], "brief.md"),
                               ([{"filename": "docs/recipe.md"}], "docs/recipe.md")):
            with self.subTest(files=files):
                self.fixture["files"] = files
                output = self.cli("ready", "7", "--reason", "facts", expected=1)
                self.assertIn(f"changes {covered}, which EPIC-1's plan approval covers", output)
                self.assertIn("--epic-reason", output)
                self.assertFalse(self.line.exists())
        self.fixture["files"] = [{"filename": "new.md", "previous_filename": "brief.md"}, {"filename": "docs/recipe.md"}]
        self.cli("ready", "7", "--reason", "Reviewer's evidence; CI passed", "--epic-reason", "Updated plan")
        self.assertIn("fid epic approve EPIC-1 --actor human:reader --reason 'Updated plan'", self.line.read_text())
        self.assertIn("git fetch -q origin trunk", self.line.read_text())
        # Execute the complete line with a local bare origin and the same
        # gh/fid stubs. A merge request without confirmation must not renew
        # the plan approval. The git wrapper disallows every network protocol.
        remote = self.scratch / "local.git"
        self.git("init", "-q", "--bare", "-b", "trunk", str(remote), cwd=self.scratch)
        self.git("push", "-q", str(remote), "trunk")
        revealed = copy.deepcopy(self.fixture["show"])
        revealed["judge_rounds"][0].update(sealed=False, verdict="MERGE")
        self.fixture["after_approval"] = revealed
        for confirmed in (False, True):
            self.fixture["confirm_merge"] = confirmed
            self.write_fixture()
            calls = self.scratch / "calls"
            calls.write_text("")
            result = subprocess.run(["sh", str(self.line)], cwd=self.scratch,
                                    env={**self.env, "ORCH_TEST_EXECUTE_LINE": "1"}, capture_output=True, text=True, timeout=20)
            self.assertEqual(result.returncode == 0, confirmed, result.stdout + result.stderr)
            self.assertEqual('"epic", "approve"' in calls.read_text(), confirmed)

    def test_saved_line_rechecks_plan_approval(self):
        self.fixture["files"] = [{"filename": "new.md", "previous_filename": "brief.md"}]
        self.cli("ready", "7", "--reason", "Reviewer's evidence; CI passed")
        self.fixture["show"]["judge_rounds"][0].update(sealed=False, verdict="MERGE")
        self.plan_binding()
        self.assertIn("affected plan approvals changed", self.execute_line(False))
        self.cli("ready", "7", "--reason", "Reviewer's evidence; CI passed", "--epic-reason", "Updated plan")
        self.assertIn('"decision": "PDN-plan"', self.line.read_text())
        # An approval with identical paths but a different decision ID is
        # a fresh binding and needs a fresh report.
        self.plan_binding("PDN-plan-new")
        self.assertIn("affected plan approvals changed", self.execute_line(False))

    def test_read_only(self):
        def snapshot():
            return {(root, str(path.relative_to(root))): path.read_bytes() for root in (self.repo, self.build)
                    for path in root.rglob("*") if path.is_file() and ".orchestration" not in path.parts}
        before = snapshot()
        self.cli("state", external=True)
        self.cli("ready", "7", "--reason", "facts", external=True)
        output = self.cli("check", "7", "TASK-1", "HOF-1", self.head, "example/project", "trunk", str(self.build), "{}", external=True, expected=1)
        self.assertIn("no revealed call", output)
        self.assertNotIn("HOLD", output)
        self.fixture["show"]["judge_rounds"][0].update(sealed=False, verdict="MERGE")
        self.cli("check", "7", "TASK-1", "HOF-1", self.head, "example/project", "trunk", str(self.build), "{}", external=True)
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
        completed = {"name": "quality", "status": "completed", "conclusion": "success",
                     "completed_at": "2026-12-30T02:00:00Z", "id": 20}
        self.fixture["pr"]["statusCheckRollup"] = [{"name": "quality", "status": "COMPLETED", "conclusion": "SUCCESS"}] * 2
        self.fixture["check_runs"] = [completed, {**completed, "id": 21}, {**completed, "id": 22, "status": "in_progress"}]
        self.write_fixture()
        with self.watcher([{}]) as (watch, _):
            watch.poll_once()
            self.assertEqual(watch.data["events"], [])
        self.fixture["pr"]["statusCheckRollup"].pop()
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

    def test_watch_loop_own_pr_only(self):
        self.sql("INSERT INTO issues VALUES ('TASK-2','EPIC-1','assured','in_progress','task')")
        other = {**self.fixture["pr"], "number": 8, "headRefOid": self.main,
                 "url": "https://github.com/example/project/pull/8", "isDraft": True, "statusCheckRollup": []}
        self.insert("INSERT INTO handoffs VALUES (?,?,?)", ("HOF-2", "TASK-2", json.dumps(
            {"id": "HOF-2", "head": other["headRefOid"], "pr": other["url"]})))
        self.fixture["other_prs"] = [other]
        loop = {str(self.build): {"epic": "EPIC-1", "pid": 123}}
        for case in ("ignored other", "ordinary draft", "other pending", "own draft", "own ignored"):
            with self.subTest(case=case):
                self.configure(person="reader", memory_mib=0, disk_free_mib={},
                               ignore=["TASK-2"] if case == "ignored other" else ["TASK-1"] if case == "own ignored" else [])
                pr = self.fixture["pr"]
                pr["isDraft"] = case == "own draft"
                pr["statusCheckRollup"] = [] if case == "own draft" else [
                    {"name": "quality", "status": "IN_PROGRESS"} if case == "own ignored" else
                    {"name": "quality", "status": "COMPLETED", "conclusion": "SUCCESS"}]
                other["statusCheckRollup"] = [{"name": "quality", "status": "IN_PROGRESS"}] if case in ("ignored other", "other pending") else []
                self.write_fixture()
                with self.watcher([loop, {}, {}, {}]) as (watch, _):
                    for _ in range(4):
                        watch.poll_once()
                    self.assertEqual(len(watch.data["events"]), 1)
                    self.assertIn("loop ended", watch.data["events"][0])
                    self.assertEqual(watch.data["busy"], {})
                (self.directory / "watch.json").unlink()

    def test_watch_loop_removed_worktree(self):
        tree = self.repo / "build"
        self.git("worktree", "move", str(self.build), str(tree))
        loop = {str(tree): {"epic": "EPIC-1", "pid": 123}}
        with self.watcher([loop]) as (watch, _):
            watch.poll_once()
        saved = json.loads((self.directory / "watch.json").read_text())
        self.assertEqual(saved["busy"][str(tree)].get("head"), self.head)
        self.git("worktree", "remove", str(tree))
        self.fixture["pr"]["statusCheckRollup"][0].update(status="IN_PROGRESS", conclusion=None)
        self.write_fixture()
        with self.watcher([{}, {}, {}]) as (watch, _):
            for _ in range(3):
                watch.poll_once()
            self.assertEqual(watch.data["events"], [])
        # Git can read the enclosing checkout's HEAD when the folder returns.
        tree.mkdir()
        self.assertEqual(self.git("rev-parse", "HEAD", cwd=tree), self.main)
        with self.watcher([{}]) as (watch, _):
            watch.poll_once()
            self.assertEqual(watch.data["events"], [])
            self.assertEqual(watch.data["busy"][str(tree)]["head"], self.head)
        # A different repository at the old worktree root is also unrelated.
        self.git("clone", "-q", str(self.repo), str(tree))
        self.assertEqual(self.git("rev-parse", "HEAD", cwd=tree), self.main)
        with self.watcher([{}]) as (watch, _):
            watch.poll_once()
            self.assertEqual(watch.data["events"], [])
            self.assertEqual(watch.data["busy"][str(tree)]["head"], self.head)
        self.fixture["pr"]["statusCheckRollup"][0].update(status="COMPLETED", conclusion="SUCCESS")
        self.write_fixture()
        with self.watcher([{}, {}]) as (watch, output):
            watch.run(1)
            self.assertIn("loop ended", output.getvalue())
            self.assertNotIn("couldn't identify", output.getvalue())
        # A driver can point at a worktree that never became readable.
        with self.watcher([{str(self.build): {"epic": "EPIC-1", "driver": 123}}, {}, {}, {}]) as (watch, _):
            for _ in range(4):
                watch.poll_once()
            self.assertEqual(len(watch.data["events"]), 1)
            self.assertIn("couldn't identify the loop's PR", watch.data["events"][0])

    def test_watch_approved_merge_and_ci(self):
        self.env["ORCH_APPROVAL_WAIT"] = "300"
        with self.watcher([{}]) as (watch, _):
            watch.poll_once()
        self.decision("approve", binding={"handoff_id": "HOF-1"})
        self.fixture["pr"].update(state="MERGED", mergeCommit={"oid": self.main})
        # The default-branch tip has advanced past this merge, and its push
        # CI is green. The approved PR's own merge is still unsettled.
        self.fixture["main"] = "a" * 40
        self.fixture["runs"][0].update(status="in_progress", conclusion="")
        self.fixture["runs"].append({"headSha": self.fixture["main"], "status": "completed", "conclusion": "success", "event": "push"})
        self.write_fixture()
        with self.watcher([{}]) as (watch, _):
            watch.poll_once()
            self.assertEqual(watch.data["events"], [])
            self.assertIn("TASK-1", watch.data["approved"])
        self.assertTrue(any(args[:2] == ["run", "list"] and "--commit" in args and args[args.index("--commit")+1] == self.main
                            for name, _, args in map(json.loads, (self.scratch / "calls").read_text().splitlines()) if name == "gh"))
        self.fixture["runs"][0].update(status="completed", conclusion="success")
        # Another visible run can finish later than the push run.
        self.fixture["runs"][0]["event"] = "workflow_dispatch"
        self.write_fixture()
        with self.watcher([{}]) as (watch, _):
            watch.poll_once()
            self.assertEqual(watch.data["events"], [])
        self.fixture["runs"][0]["event"] = "push"
        self.fixture["runs"].append({"headSha": self.main, "status": "queued", "conclusion": "", "event": "workflow_dispatch"})
        self.write_fixture()
        with self.watcher([{}]) as (watch, _):
            watch.poll_once()
            self.assertEqual(watch.data["events"], [])
        self.fixture["runs"][-1].update(status="completed", conclusion="success")
        self.write_fixture()
        with self.watcher([{}, {}]) as (watch, output):
            watch.run(1)
            self.assertIn("approved and merged", output.getvalue())
            self.assertIn("trunk CI: success", output.getvalue())
            self.assertNotIn("HOLD", output.getvalue())
            self.assertEqual(watch.data["approved"], {})

    def test_watch_keeps_approval_after_warning(self):
        with self.watcher([{}]) as (watch, _):
            watch.poll_once()
        self.decision("approve", binding={"handoff_id": "HOF-1"})
        self.env["ORCH_WAIT"] = "1"
        self.assertIn("not merged", self.cli("watch", "1", report_state=False))
        self.assertIn("nothing needed you", self.cli("watch", "1", report_state=False))
        approvals = json.loads((self.directory / "watch.json").read_text())["approved"]
        self.assertIn("TASK-1", approvals)
        self.assertTrue(approvals["TASK-1"]["warned"])
        self.fixture["pr"].update(state="MERGED", mergeCommit={"oid": self.main})
        self.assertIn("approved and merged", self.cli("watch", "1", report_state=False))
        self.assertIn("nothing needed you", self.cli("watch", "1", report_state=False))
        self.fixture["pr"]["state"] = "OPEN"
        self.decision("approve", identifier="PDN-second", binding={"handoff_id": "HOF-1"})
        self.assertIn("not merged", self.cli("watch", "1", report_state=False))
        self.fixture["pr"]["state"] = "CLOSED"
        self.assertIn("closed, not merged", self.cli("watch", "1", report_state=False))
        self.assertEqual(json.loads((self.directory / "watch.json").read_text())["approved"], {})

    def test_watch_rework_allowance_follows_task(self):
        self.env["ORCH_ALLOWANCE_WAIT"] = "300"
        self.sql("INSERT INTO issues VALUES ('TASK-2','EPIC-1','assured','in_progress','task');"
                 "INSERT INTO holds VALUES ('old','TASK-1','2026-12-30T01:00:00Z',NULL,'2026-12-30T02:00:00Z');"
                 "INSERT INTO holds VALUES ('earlier-claim','TASK-1','2026-12-30T02:30:00Z','old',NULL);"
                 "INSERT INTO holds VALUES ('old2','TASK-2','2026-12-30T01:00:00Z',NULL,'2026-12-30T02:00:00Z');")
        with self.watcher([{}]) as (watch, _):
            watch.poll_once()
        self.decision("rework-allowance")
        self.sql("INSERT INTO holds VALUES ('other','TASK-2','2026-12-30T04:00:00Z','old2',NULL)")
        loop = {str(self.build): {"epic": "EPIC-1", "pid": 123}}
        with self.watcher([loop]) as (watch, _):
            watch.poll_once()
            self.assertIn("TASK-1", watch.data["allowed"])
            self.assertEqual(watch.data["events"], [])
        self.sql("INSERT INTO holds VALUES ('resumed','TASK-1','2026-12-30T04:00:00Z','old',NULL)")
        with self.watcher([{}]) as (watch, _):
            watch.poll_once()
            self.assertEqual(watch.data["allowed"], {})
            self.assertEqual(watch.data["events"], [])

    def test_watch_first_cursor_race(self):
        self.decision("approve", identifier="PDN-old", binding={"handoff_id": "HOF-1"})
        self.decision("accept", identifier="PDN-old-accept")
        self.sql("INSERT INTO merge_holds VALUES ('HLD-old','HOF-1')")
        self.env["ORCH_APPROVAL_WAIT"] = "300"
        with self.watcher([{}]) as (watch, _):
            query = watch.project.query
            def add_after_cursor(statement):
                rows = query(statement)
                if "max(rowid)" in statement and "FROM person_decisions" in statement:
                    self.decision("answer", identifier="PDN-new-answer")
                    self.decision("approve", identifier="PDN-new-approve", binding={"handoff_id": "HOF-1"})
                    self.decision("accept", identifier="PDN-new-accept")
                    self.sql("INSERT INTO merge_holds VALUES ('HLD-new','HOF-1')")
                elif "p.kind='approve'" in statement:
                    self.assertEqual([row["id"] for row in rows], ["PDN-old"])
                return rows
            with mock.patch.object(watch.project, "query", side_effect=add_after_cursor):
                watch.poll_once()
            self.assertEqual(watch.data["approved"]["TASK-1"]["id"], "PDN-new-approve")
            self.assertEqual(watch.data["cursor"], 5)
            self.assertEqual(watch.data["holds"], 2)
            self.assertEqual(watch.data["events"], ["decision answer on TASK-1 (PDN-new-answer)",
                                                    "decision accept on TASK-1 (PDN-new-accept)",
                                                    "person placed a merge hold on TASK-1 (HLD-new)"])
        with self.watcher([{}]) as (watch, output):
            watch.run(1)
            self.assertIn("PDN-new-answer", output.getvalue())
            self.assertNotIn("* decision accept on TASK-1 (PDN-old-accept)", output.getvalue())
        with self.watcher([{}]) as (watch, _):
            watch.poll_once()
            self.assertEqual(watch.data["events"], [])

    def test_watch_retries_failed_recovery(self):
        self.decision("approve", identifier="PDN-old", binding={"handoff_id": "HOF-1"})
        self.sql("INSERT INTO merge_holds VALUES ('HLD-old','HOF-1')")
        self.env["ORCH_APPROVAL_WAIT"] = "300"
        with self.watcher([{}]) as (watch, _):
            query = watch.project.query
            def fail_recovery(statement):
                if "p.kind='approve'" in statement:
                    self.decision("answer", identifier="PDN-new")
                    self.sql("INSERT INTO merge_holds VALUES ('HLD-new','HOF-1')")
                    raise orch.ReadError("recovery failed")
                return query(statement)
            with mock.patch.object(watch.project, "query", side_effect=fail_recovery):
                watch.poll_once()
            self.assertIn("recovery failed", watch.errors)
        saved = json.loads((self.directory / "watch.json").read_text())
        self.assertEqual((saved["cursor"], saved["holds"]), (1, 1))
        self.assertTrue(saved.get("recover"))
        with self.watcher([{}]) as (watch, _):
            watch.poll_once()
            self.assertIn("TASK-1", watch.data["approved"])
            self.assertEqual(watch.data["approved"]["TASK-1"]["id"], "PDN-old")
            self.assertEqual(watch.data["events"], ["decision answer on TASK-1 (PDN-new)",
                                                    "person placed a merge hold on TASK-1 (HLD-new)"])
            self.assertFalse(watch.data.get("recover"))
            self.assertEqual((watch.data["cursor"], watch.data["holds"]), (2, 2))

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

    def test_watch_warning_grace(self):
        self.configure(person="reader", memory_mib=10**12, disk_free_mib={str(self.scratch): 10**12})
        with self.watcher([{}] * 6) as (watch, _):
            for _ in range(4):
                watch.poll_once()
                self.assertEqual(watch.data["events"], [])
            watch.poll_once()
            self.assertEqual(len(watch.data["events"]), 2)
            self.assertTrue(any("LOW MEMORY" in e for e in watch.data["events"]))
            self.assertTrue(any("LOW DISK" in e for e in watch.data["events"]))
            watch.poll_once()
            self.assertEqual(len(watch.data["events"]), 2)
        self.configure(person="reader", memory_mib=0, disk_free_mib={})
        self.fixture["sql_fail"] = True
        self.write_fixture()
        with self.watcher([{}] * 4) as (watch, _):
            count = len(watch.data["events"])
            for _ in range(3):
                watch.poll_once()
                self.assertEqual(len(watch.data["events"]), count)
            watch.poll_once()
            self.assertIn("can't read the ledger", watch.data["events"][-1])

    def test_ignore(self):
        self.env["ORCH_APPROVAL_WAIT"] = self.env["ORCH_ALLOWANCE_WAIT"] = "300"
        with self.watcher([{}]) as (watch, _):
            watch.poll_once()
        self.decision("accept", subject="EPIC-1", identifier="PDN-visible")
        self.assertIn("PDN-visible", self.cli("watch", "1", report_state=False))
        self.decision("approve", identifier="PDN-approve", binding={"handoff_id": "HOF-1"})
        self.decision("rework-allowance", identifier="PDN-allowance")
        with self.watcher([{}]) as (watch, _):
            watch.poll_once()
            self.assertIn("TASK-1", watch.data["approved"])
            self.assertIn("TASK-1", watch.data["allowed"])
        self.decision("accept", identifier="PDN-pending")
        self.decision("answer", identifier="PDN-fourth")
        with self.watcher([{}]) as (watch, _):
            watch.poll_once()
            self.assertTrue(watch.data["events"])
        self.configure(person="reader", ignore=["TASK-1"], memory_mib=0, disk_free_mib={})
        self.decision("accept", identifier="PDN-fifth")
        self.assertIn("PDN-visible", self.cli("state"))
        self.assertNotIn("TASK-1", self.cli("state"))
        self.env["ORCH_WAIT"] = "1"
        self.assertIn("nothing needed you", self.cli("watch", "1", report_state=False))
        saved = json.loads((self.directory / "watch.json").read_text())
        self.assertEqual(saved["approved"], {})
        self.assertEqual(saved["allowed"], {})
        self.decision("accept", identifier="PDN-ignored")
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
