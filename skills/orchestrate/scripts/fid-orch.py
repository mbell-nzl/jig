#!/usr/bin/env python3
"""Read-only orchestration report for a fid project. See ../handover.md."""
import argparse
import collections
import dataclasses
import json
import math
import os
from pathlib import Path
import posixpath
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from urllib.parse import quote as url_quote


PR_FIELDS = "number,title,url,state,isDraft,headRefOid,baseRefName,mergeStateStatus,statusCheckRollup"
PENDING = {"QUEUED", "IN_PROGRESS", "PENDING", "REQUESTED", "WAITING", "EXPECTED"}
PASSING = {"SUCCESS", "NEUTRAL", "SKIPPED"}
FAILING = {"FAILURE", "ERROR", "CANCELLED", "TIMED_OUT", "ACTION_REQUIRED", "STARTUP_FAILURE", "STALE"}
# Only conditions independent of the judge and applicable to a person's
# merge. The other fid conditions concern automatic merge delegation.
READINESS_BLOCKERS = {
    "merge-held": ("person placed a merge hold", "merge held"),
    "reviews-not-approved": ("required reviews haven't approved", "reviews missing"),
    "lane-changed": ("lane changed since hand-off", "lane changed"),
    "policy-unavailable": ("project policy unavailable", "policy unavailable"),
    "base-not-current": ("hand-off base is not current", "stale base"),
    "epic-run-target": ("hand-off targets an epic branch", "epic branch"),
}


class ReadError(Exception):
    pass


def read(*args, cwd=None):
    # Do not echo command output on failure: fid reads can contain judge data.
    try:
        result = subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=90)
    except (OSError, subprocess.TimeoutExpired):
        raise ReadError(f"couldn't run {args[0]} {args[1]}") from None
    if result.returncode:
        raise ReadError(f"{args[0]} {args[1]} failed (exit {result.returncode})")
    return result.stdout.strip()


def read_json(*args, cwd=None):
    try:
        return json.loads(read(*args, cwd=cwd))
    except ValueError:
        raise ReadError(f"{args[0]} {args[1]} returned invalid JSON") from None


def sql_text(value):
    return "'" + value.replace("'", "''") + "'"


def load_json(path, default):
    try:
        return json.loads(path.read_text())
    except FileNotFoundError:
        return default
    except (OSError, ValueError):
        raise ReadError(f"couldn't read {path}; check it before continuing") from None


def save(path, contents):
    """Replace atomically, so an interrupted watcher retains its last reading."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
        try:
            stream.write(contents)
            stream.flush()
            os.fsync(stream.fileno())
            stream.close()
            temp.replace(path)
        finally:
            if temp.exists():
                temp.unlink()


def check_name(check):
    return check.get("name") or check.get("context") or "unnamed"


def ci(checks):
    """Keep pending separate from failure: watch must wait for *all* checks."""
    states = []
    for check in checks:
        status = check.get("status")
        if status is None:  # Legacy GitHub StatusContext
            state = check.get("state")
        elif status == "COMPLETED":
            state = check.get("conclusion")
        elif status in PENDING:
            state = "PENDING"
        else:
            state = "UNKNOWN"
        states.append((check_name(check), state))
    if any(state in PENDING for _, state in states):
        return "running"
    if any(state not in PASSING | FAILING for _, state in states):
        return "unknown"
    failed = [name for name, state in states if state in FAILING]
    if failed:
        return "red: " + ", ".join(failed[:3])
    return "green" if any(state == "SUCCESS" for _, state in states) else "not run"


@dataclasses.dataclass
class Assessment:
    task: dict
    problems: list
    show: dict = dataclasses.field(default_factory=dict)
    tree: str = ""
    judge: bool = False
    short: list = dataclasses.field(default_factory=list)

    def block(self, detail, short=None, priority=1):
        self.problems.append(detail)
        self.short.append((priority, short or detail))


class Project:
    def __init__(self):
        self.root = Path(self.worktrees()[0]["worktree"])
        self.directory = self.root / ".orchestration"
        self.config = load_json(self.directory / "orch.json", {})
        self.ignore = set(self.config.get("ignore", []))
        origin = read("git", "remote", "get-url", "origin", cwd=self.root)
        match = re.fullmatch(r"(?:https?://|ssh://(?:git@)?|git@)github\.com[:/]([\w.-]+/[\w.-]+)", origin)
        if not match:
            raise ReadError("origin must name a GitHub repository")
        self.repo = match[1].removesuffix(".git")
        branch = read("git", "symbolic-ref", "refs/remotes/origin/HEAD", cwd=self.root)
        if not branch.startswith("refs/remotes/origin/"):
            raise ReadError("origin/HEAD must name an origin branch")
        self.default = branch.removeprefix("refs/remotes/origin/")
        if not isinstance(self.config.get("judge", True), bool):
            raise ReadError("orch.json judge must be true or false")

    @staticmethod
    def worktrees():
        # -z preserves spaces, newlines and backslashes in checkout paths.
        output = read("git", "worktree", "list", "--porcelain", "-z")
        return [dict(field.partition(" ")[::2] for field in tree.split("\0") if field)
                for tree in output.split("\0\0") if tree]

    def gh(self, *args):
        return read_json("gh", *args, "--repo", self.repo, cwd=self.root)

    def query(self, statement):
        try:
            rows = read_json("fid", "sql", statement, cwd=self.root)
            if not isinstance(rows, list):
                raise ReadError("fid sql returned no row list")
            return rows
        except ReadError as error:
            raise ReadError(f"can't read the ledger: {error}") from None

    def fid(self, *args, cwd=None):
        result = read_json("fid", *args, "--json", cwd=cwd or self.root)
        if not isinstance(result, dict) or result.get("ok") is False or not isinstance(result.get("result"), dict):
            raise ReadError(f"fid {args[0]} returned no result")
        return result["result"]

    def prs(self):
        prs = self.gh("pr", "list", "--state", "open", "--limit", "1000", "--json", PR_FIELDS)
        if len(prs) >= 1000:
            raise ReadError("too many open PRs to read them all")
        return prs

    def task(self, url):
        changes = ("FROM review_rounds r WHERE r.task_id=i.id "
                   "AND json_extract(r.record_json,'$.stream') IN ('primary','separate') "
                   "AND json_extract(r.record_json,'$.verdict')='CHANGES'")
        rows = self.query("SELECT h.task_id AS task, h.id AS handoff, "
                          "json_extract(h.record_json,'$.head') AS head, i.lane, i.parent_id AS epic, i.status, "
                          f"(SELECT count(*) {changes} AND r.handoff_id=h.id "
                          "AND h.rowid=(SELECT max(x.rowid) FROM handoffs x WHERE x.task_id=i.id)) AS changes, "
                          f"(SELECT count(*) {changes}) AS changes_total "
                          "FROM handoffs h JOIN issues i ON i.id=h.task_id "
                          f"WHERE json_extract(h.record_json,'$.pr')={sql_text(url)} "
                          "ORDER BY h.rowid DESC LIMIT 1")
        return rows[0] if rows else {}

    def rounds(self, task):
        # Never select the judge's payload, even for earlier versions.
        rows = self.query("SELECT id, handoff_id, json_extract(record_json,'$.stream') AS stream, "
                          "json_extract(record_json,'$.verdict') AS verdict, "
                          "json_extract(record_json,'$.findings') AS findings FROM review_rounds "
                          f"WHERE task_id={sql_text(task)} AND json_extract(record_json,'$.stream') IN ('primary','separate') "
                          "ORDER BY rowid DESC")
        for row in rows:
            row["findings"] = json.loads(row["findings"] or "[]")
        return rows

    def checks(self, pr):
        checks = pr["statusCheckRollup"]
        counts = collections.Counter(check_name(c) for c in checks if c.get("status") == "COMPLETED")
        repeats = {name for name, count in counts.items() if count > 1}
        if not repeats:
            return checks
        # gh's rollup does not expose check run IDs. REST gives the exact
        # completion time and ID, including superseded runs.
        pages = read_json("gh", "api", "--paginate", "--slurp",
                          f"repos/{self.repo}/commits/{pr['headRefOid']}/check-runs?filter=all&per_page=100", cwd=self.root)
        latest = {}
        for page in pages:
            for run in page["check_runs"]:
                name = run["name"]
                # Any unfinished run outranks the completed runs for its name.
                key = (run["status"] != "completed", run.get("completed_at") or "", run["id"])
                if name not in latest or key > latest[name][0]:
                    latest[name] = (key, run)
        if not repeats <= latest.keys():
            raise ReadError("couldn't resolve repeated GitHub checks")
        return [c for c in checks if c.get("status") is None or check_name(c) not in latest] + [
            {"name": name, "status": "PENDING"} if key[0] else
            {"name": name, "status": "COMPLETED", "conclusion": run["conclusion"].upper()}
            for name, (key, run) in latest.items()]

    def assess(self, pr, task, tree=None):
        result = Assessment(task, [])
        bad = result.block
        if pr["url"] != f"https://github.com/{self.repo}/pull/{pr['number']}":
            bad("PR identity doesn't match this repository", "wrong PR", 0)
        if pr["state"] != "OPEN":
            bad("PR is " + pr["state"], priority=0)
        if pr["baseRefName"] != self.default:
            bad(f"targets {pr['baseRefName']}, expected {self.default}", "wrong target", 0)
        if pr["isDraft"]:
            bad("draft")
        if pr["mergeStateStatus"] != "CLEAN":
            bad("GitHub says " + pr["mergeStateStatus"], "GitHub " + pr["mergeStateStatus"])
        head = pr["headRefOid"]
        comparison = read_json("gh", "api", f"repos/{self.repo}/compare/{url_quote(self.default, safe='')}...{head}", cwd=self.root)
        if comparison.get("behind_by") != 0:
            bad(f"behind {self.default} by {comparison.get('behind_by', '?')}", f"behind {comparison.get('behind_by', '?')}")
        checks = self.checks(pr)
        status = ci(checks)
        if status != "green":
            bad("CI " + status, "CI " + status.partition(":")[0])
        if not task:
            bad("no hand-off", priority=0)
            return result
        task_status = task["status"]
        if task_status != "in_review":
            if task["status"] == "in_progress" and task["changes"]:
                bad(f"changes asked for ({task['changes']}x)", priority=0)
            bad(f"task status is {task['status']}", task["status"], 0)
        if task["head"] != head:
            bad("PR head isn't the handed-off version", "head moved", 0)
        trees = [entry["worktree"] for entry in self.worktrees() if entry.get("HEAD") == head
                 and not entry.get("prunable") and (tree is None or entry["worktree"] == tree)]
        if not trees:
            bad(f"no worktree at {head[:8]} for fid's checks", "no worktree", 0)
            return result
        result.tree = trees[0]
        show = result.show = self.fid("show", task["task"], cwd=result.tree)
        if show["issue"]["status"] != task_status:
            task_status = show["issue"]["status"]
            bad(f"task status changed to {task_status} during the check", f"status {task_status}", 0)
        handoff = show.get("handoff") or {}
        if (show["issue"]["id"], handoff.get("id"), handoff.get("head"), handoff.get("pr")) != (
                task["task"], task["handoff"], head, pr["url"]):
            bad("hand-off isn't current", "hand-off moved", 0)
        if read("git", "rev-parse", "HEAD", cwd=result.tree) != head:
            bad("worktree HEAD moved during the check", "worktree moved", 0)
        # fid computes reviews-not-approved from the frozen profiles, review
        # currency, dispositions and separate-review policy. Never use Ready
        # or judge-not-merge: both depend on the sealed judge's verdict.
        readiness = show.get("merge_readiness") or {}
        if task_status != "in_review":
            pass  # fid reports merge readiness only for tasks in review.
        elif (readiness.get("head") != head or not isinstance(readiness.get("missing"), list)
                or not isinstance(readiness.get("required_github_checks"), list)):
            bad("fid did not report review readiness for this head", "readiness missing", 0)
        else:
            for key, (message, short) in READINESS_BLOCKERS.items():
                if key in readiness["missing"]:
                    bad(message, short, 0)
            successful = {c.get("name") or c.get("context") for c in checks
                          if (c.get("status") == "COMPLETED" and c.get("conclusion") == "SUCCESS")
                          or c.get("state") == "SUCCESS"}
            for name in readiness.get("required_github_checks", []):
                if name not in successful:
                    bad(f"GitHub check {name} not successful", f"{name} missing")
        # Even an explicitly judge-free project must honour a recorded call.
        recorded = any(r.get("handoff_id") == task["handoff"] or r.get("current") is True
                       for r in show.get("judge_rounds", []))
        result.judge = recorded or self.config.get("judge", True)
        if result.judge and not recorded:
            bad("no judge round recorded for this version", "no judge round", 0)
        if not isinstance(show.get("checks"), list):
            bad("fid did not report checks", "fid checks missing")
        else:
            for check in show["checks"]:
                if check.get("required") is True and check.get("satisfied") is not True:
                    bad(f"fid check {check['name']} not satisfied", f"fid {check['name']} missing")
        for warning in show.get("warnings") or []:
            # Warnings are free text, so report their kinds only.
            if warning.get("kind") in {"policy-unavailable", "comparison-unavailable", "checks-not-configured", "test-paths-not-configured"}:
                bad("fid warning: " + warning["kind"], warning["kind"])
        return result

    def affected_plans(self, files):
        rows = self.query("SELECT p.subject_id AS epic, p.id, p.binding_json AS binding FROM person_decisions p "
                          "JOIN issues i ON i.id=p.subject_id JOIN workflow_states w ON w.workflow_id=i.workflow_id "
                          "AND w.state=i.status WHERE p.kind='approve-epic' "
                          "AND w.category NOT IN ('completed','cancelled') "
                          "AND p.rowid=(SELECT max(x.rowid) FROM person_decisions x "
                          "WHERE x.kind='approve-epic' AND x.subject_id=p.subject_id)")
        affected = {}
        for row in rows:
            snapshot = json.loads(row["binding"]).get("snapshot") or {}
            documents = (snapshot.get("documents") or {}).get("files") or []
            paths = {d["path"] for d in documents} | {v.get("recipe") for v in snapshot.get("validations", [])
                                                     if v.get("verifier") == "human"}
            changed = sorted({posixpath.normpath(p) for p in paths if p}.intersection(files))
            if changed:
                affected[row["epic"]] = {"decision": row["id"], "paths": changed}
        return affected

    def changed_files(self, pr, assessment):
        # REST includes both names of renames.
        pages = read_json("gh", "api", "--paginate", "--slurp",
                          f"repos/{self.repo}/pulls/{pr['number']}/files?per_page=100", cwd=self.root)
        files = [file for page in pages for file in page]
        if len(files) >= 3000:
            assessment.block("too many changed files to check plan approvals")
        paths = {f[key] for f in files for key in ("filename", "previous_filename") if f.get(key)}
        return files, paths, self.affected_plans(paths)

    def runs(self, commit=None):
        args = ["run", "list", "--branch", self.default, "--limit", "1000",
                "--json", "headSha,status,conclusion,event"]
        if commit:
            args += ["--commit", commit]
        runs = self.gh(*args)
        if len(runs) >= 1000:
            raise ReadError("too many CI runs to read them all")
        return [run for run in runs if commit is None or run["headSha"] == commit]

    def loops(self):
        """Find only this repository's registered worktrees and loop drivers."""
        trees = {Path(tree["worktree"]).resolve() for tree in self.worktrees()}
        found = {}
        for proc in Path("/proc").iterdir():
            if not proc.name.isdigit():
                continue
            try:
                argv = (proc / "cmdline").read_bytes().decode(errors="replace").split("\0")[:-1]
                cwd = Path(os.readlink(proc / "cwd")).resolve()
                if len(argv) < 2 or cwd not in trees:
                    continue
                if re.fullmatch(r"python[\d.]*", Path(argv[0]).name) and Path(argv[1]).parts[-2:] == ("loops", "loop.py"):
                    env = (proc / "environ").read_bytes().split(b"\0")
                    epic = next((e[10:].decode() for e in env if e.startswith(b"LOOP_EPIC=")), "?")
                    log = os.readlink(proc / "fd/1")
                    found.setdefault(str(cwd), {}).update(epic=epic, log=log, pid=int(proc.name))
                elif Path(argv[0]).name in {"sh", "bash", "dash"} and Path(argv[1]).name == "fid-loop.sh":
                    args = iter(argv[2:])
                    positional = []
                    for arg in args:
                        if arg == "--at":
                            next(args, None)
                        elif arg not in {"--when-approved", "--git-isolated"}:
                            positional.append(arg)
                    if len(positional) == 2:
                        tree = str((cwd / positional[0]).resolve())
                        entry = found.setdefault(tree, {})
                        entry.setdefault("epic", positional[1])
                        entry["driver"] = int(proc.name)
            except (OSError, UnicodeError):
                continue  # Process exited, or belongs to another user.
        return found

    def resources(self):
        warnings = {}
        available = re.search(r"^MemAvailable:\s+(\d+)", Path("/proc/meminfo").read_text(), re.M)
        memory = int(available[1]) // 1024
        parts = [f"{memory} MiB memory free"]
        if memory < self.config.get("memory_mib", 1500):
            warnings["memory"] = f"LOW MEMORY: {memory} MiB available"
        for path, minimum in self.config.get("disk_free_mib", {"/tmp": 800}).items():
            disk = Path(path)
            if not disk.is_absolute():
                disk = self.root / disk
            try:
                free = shutil.disk_usage(disk).free // (1024 * 1024)
            except OSError:
                warnings[f"disk:{path}"] = f"can't read disk space at {path}"
                continue
            parts.append(f"{path}: {free} MiB free")
            if free < minimum:
                warnings[f"disk:{path}"] = f"LOW DISK: {path} has {free} MiB free"
        return ", ".join(parts), warnings


def last_log(loop):
    """Read a bounded tail, omitting noisy and potentially judge-bearing lines."""
    path = Path(loop.get("log", ""))
    try:
        if not path.is_file():
            return "starting", "?"
        with path.open("rb") as stream:
            offset = max(0, path.stat().st_size - 65536)
            stream.seek(offset)
            lines = stream.read(65536).decode(errors="replace").splitlines()
            if offset:
                lines = lines[1:]  # the first line may be a fragment
        for line in reversed(lines):
            if not line.strip() or line.startswith(("usage", "backup", "fid (", "reusing", "log ")):
                continue
            # Judge starts are safe, but error payloads and arbitrary judge
            # output are not. Do not print those even after a loop ends.
            if re.search(r"judge|\b(?:MERGE|HOLD)\b", line, re.I):
                if re.match(r"^judge: [\w-]+ \(", line):
                    line = " ".join(line.split()[:2])
                else:
                    continue
            # Work-start lines include a session output directory that takes
            # up most of a screen. The task and kind are the useful part.
            line = re.sub(r" \(/[^\n]*\)$", "", line)
            age = max(0, int((time.time() - path.stat().st_mtime) / 60))
            return line[:420], f"{age} min"
    except OSError:
        pass
    return "no readable log line", "?"


def state(project, include_watch=True):
    """Keep every category visible, even if one of its reads fails."""
    sections = []
    try:
        remote = read_json("gh", "api", f"repos/{project.repo}/branches/{url_quote(project.default, safe='')}", cwd=project.root)
        sha = remote["commit"]["sha"]
        runs = project.runs(sha)
        head = read("git", "rev-parse", "HEAD", cwd=project.root)
        branch = read("git", "rev-parse", "--abbrev-ref", "HEAD", cwd=project.root)
        if runs:
            statuses = ", ".join(sorted({r["conclusion"] or r["status"] for r in runs if r["headSha"] == sha}))
            match = "matches" if head == sha and branch == project.default else "differs"
            sections.append([f"{project.default} {sha[:8]} CI {statuses}; checkout {branch}@{head[:8]} {match}"])
        else:
            sections.append([f"{project.default} {sha[:8]} CI not run; checkout {branch}@{head[:8]} "
                             + ("matches" if head == sha and branch == project.default else "differs")])
    except ReadError as error:
        sections.append([f"default branch: {error}"])
    loops = project.loops()
    lines = []
    for _, loop in sorted(loops.items()):
        line, age = last_log(loop) if "log" in loop else ("waiting in fid-loop.sh", "?")
        lines.append(f"  {line} ({age}, {loop['epic']})")
    sections.append([f"Loops ({len(lines)})", *lines])
    lines = []
    try:
        for pr in project.prs():
            task = {}
            try:
                task = project.task(pr["url"])
                if task.get("task") in project.ignore:
                    continue
                result = project.assess(pr, task)
                reasons = [short for _, short in sorted(result.short, key=lambda item: item[0])]
                standing = "READY for the person" if not reasons else "not ready: " + ", ".join(reasons)
            except ReadError as error:
                standing = f"not ready: {error}"
            history = f" (sent back {task['changes_total']}x in all)" if task.get("changes_total") else ""
            lines.append(f"  #{pr['number']} {task.get('task', '')}{history} {standing}")
        sections.append([f"Open PRs ({len(lines)})", *lines])
    except ReadError as error:
        sections.append([f"Open PRs: {error}"])
    try:
        needs = project.fid("status")["needs_you"]
        kinds = collections.defaultdict(list)
        for item in needs:
            subject = (item.get("subject") or {}).get("id", "project")
            if subject not in project.ignore:
                validation = re.search(r"\bV[0-9]+\b", item.get("summary", "")) if "validation" in item["kind"] else None
                kinds[item["kind"]].append(subject + (" " + validation[0] if validation else ""))
        sections.append(["Needs the person", *(f"  {kind}: {', '.join(ids)}" for kind, ids in kinds.items())])
    except ReadError as error:
        sections.append([f"Needs the person: {error}"])
    try:
        ignored = "".join(f" AND subject_id!={sql_text(task)}" for task in project.ignore)
        decisions = project.query("SELECT kind, subject_id AS subject, decided_at AS at, id FROM person_decisions "
                                  "WHERE actor LIKE 'human:%'" + ignored + " ORDER BY rowid DESC LIMIT 4")
        sections.append(["Last decisions", *(f"  {d['kind']} {d['subject']} {d['at'][:16]}Z {d['id']}" for d in decisions)])
    except ReadError as error:
        sections.append([f"Last decisions: {error}"])
    if include_watch:
        try:
            watch = load_json(project.directory / "watch.json", {})
            last_report = visible_events(project, watch.get("events") or watch.get("last_report") or [])
            if last_report:
                sections.append(["Last watch report", *("  " + event for event in last_report)])
        except ReadError as error:
            sections.append([f"Watch report: {error}"])
    resources, warnings = project.resources()
    sections.append(["Machine: " + resources, *warnings.values()])
    # Allocate spare lines across categories, with an explicit omitted count.
    width, height = shutil.get_terminal_size((120, 24))
    budget = max(0, min(height, 24) - len(sections) - 2)
    counts = [0] * len(sections)
    while budget and any(count < len(section) - 1 for count, section in zip(counts, sections)):
        for i, section in enumerate(sections):
            if budget and counts[i] < len(section) - 1:
                counts[i] += 1
                budget -= 1
    print(f"{project.root.name} {datetime.now(timezone.utc):%Y-%m-%d %H:%MZ}")
    for section, count in zip(sections, counts):
        omitted = len(section) - 1 - count
        if omitted:
            section[0] += f" ({omitted} more; use fid status / ready for details)"
        for line in section[:count + 1]:
            line = " ".join(line.splitlines())
            if len(line) >= width:
                line = line[:max(0, width - 4)] + "..."
            print(line)


def command(project, pr, assessment, affected, reason, epic_reason):
    for text in (reason, epic_reason):
        if text is not None and (not text.strip() or re.search(r'["$`\\<>!\x00-\x1f\x7f]', text)):
            raise ReadError('a reason must be nonempty and cannot contain " $ ` \\ < > ! or control characters')
    if affected and not epic_reason:
        raise ReadError("this merge lapses a plan approval: give --epic-reason too")
    person = project.config.get("person", "mark")
    task = assessment.task["task"]
    handoff = assessment.task["handoff"]
    actor = "human:" + person
    quote = shlex.quote
    approve = shlex.join(["fid", "approve", task, "--actor", actor, "--reason", reason])
    receipt = quote(f"✓ Approved {re.escape(task)} · decision PDN-[0-9a-f]{{6}}")
    check = shlex.join(["python3", "-I", str(Path(__file__).resolve()), "check", str(pr["number"]), task, handoff,
                        pr["headRefOid"], project.repo, project.default, assessment.tree, json.dumps(affected, sort_keys=True)])
    if assessment.judge:
        check += " --require-judge"
    merge = shlex.join(["gh", "pr", "merge", str(pr["number"]), "--repo", project.repo, "--merge",
                        "--match-head-commit", pr["headRefOid"]])
    line = (f"(cd {quote(assessment.tree)} && approval=$({approve}) && "
            f"[ \"$(printf '%s\\n' \"$approval\" | wc -l)\" -eq 1 ] && "
            f"printf '%s\\n' \"$approval\" | grep -Ex {receipt} && "
            f"{check} && {merge}")
    if affected:
        merged = shlex.join(["gh", "pr", "view", str(pr["number"]), "--repo", project.repo,
                             "--json", "state", "--jq", ".state"])
        line += f' && merged=$({merged}) && [ "$merged" = MERGED ]'
        line += " && " + shlex.join(["git", "fetch", "-q", "origin", project.default])
        for epic in sorted(affected):
            line += " && " + shlex.join(["fid", "epic", "approve", epic, "--actor", actor, "--reason", epic_reason])
    return line + ")"


def ready(project, args):
    pr = project.gh("pr", "view", str(args.pr), "--json", PR_FIELDS + ",body")
    task = project.task(pr["url"])
    print(f"#{pr['number']} {pr['title']}")
    if task.get("changes_total"):
        print(f"{task['task']} sent back {task['changes_total']}x in all")
    assessment = project.assess(pr, task)
    affected = {}
    if task and assessment.show:
        print(f"{task['task']} {task['lane']} {task['handoff']} @{pr['headRefOid'][:8]}; fid checks from {assessment.tree}")
        rounds = project.rounds(task["task"])
        print("Review rounds (newest first):")
        for row in rounds[:12]:
            counts = collections.Counter(f["severity"] for f in row["findings"])
            print(f"  {row['id']} {row['handoff_id']} {row['stream']} {row['verdict']} {dict(counts)}")
            if row["handoff_id"] == task["handoff"]:
                for finding in row["findings"]:
                    print(f"    {finding['severity']}: {finding.get('summary', '')[:300]}")
        files, paths, affected = project.changed_files(pr, assessment)
        major_paths = set()
        for row in rounds:
            for finding in row["findings"]:
                location = finding.get("location") or {}
                if finding["severity"] in {"major", "blocker", "critical"} and isinstance(location, dict):
                    major_paths.add(location.get("file"))
        print(f"{len(files)} files changed; major findings by changed file: "
              + (", ".join(sorted(major_paths & paths)) or "none recorded"))
        floor = assessment.show.get("floor") or {}
        if floor.get("lane") == "assured":
            print("Assured floor: " + (", ".join((floor.get("paths") or []) + (floor.get("hard_paths") or [])) or "no paths listed"))
        if assessment.show.get("no_other_model_review") is True:
            print("NOTE: fid reports no other-model review")
        if assessment.show.get("no_separate_review") is True:
            print("Separate review disabled by policy")
        for epic, binding in affected.items():
            print(f"NOTE: changes {', '.join(binding['paths'])}, which {epic}'s plan approval covers; the merge lapses it")
        if any(path.startswith("loops/") for path in paths):
            print("NOTE: changes loops/; follow after-merge.sh's stop before the fast-forward")
        print("Criteria (check the description gives evidence for each):")
        for criterion in assessment.show["issue"]["acceptance_criteria"]:
            print("  - " + (criterion["text"] if isinstance(criterion, dict) else criterion))
    if not args.no_body:
        print("Description:\n" + pr["body"])
    if assessment.problems:
        print("NOT READY: " + "; ".join(assessment.problems))
        if args.reason is not None:
            raise ReadError("no command written")
        return 1
    print("READY for the person")
    if args.reason is not None:
        line = command(project, pr, assessment, affected, args.reason, args.epic_reason)
        syntax = subprocess.run(["sh", "-n"], input=line, text=True, capture_output=True)
        if syntax.returncode:
            raise ReadError("generated line failed shell syntax check; no command written")
        path = project.directory / f"line-{pr['number']}.txt"
        save(path, line + "\n")
        print(f"Saved {path}. At the prompt type {task['task']} only if it shows {task['handoff']}; otherwise press Enter.")
        print(line)
    return 0


def check_saved_line(project, args):
    """Recheck the report's bindings and readiness after the person approves."""
    if (project.repo, project.default) != (args.repo, args.base):
        raise ReadError("the repository or default branch changed")
    pr = project.gh("pr", "view", str(args.pr), "--json", PR_FIELDS)
    task = project.task(pr["url"])
    if (pr["number"], pr["headRefOid"], task.get("task"), task.get("handoff")) != (
            args.pr, args.head, args.task, args.handoff):
        raise ReadError("the PR or hand-off moved; ask for a fresh report")
    assessment = project.assess(pr, task, tree=args.tree)
    if not assessment.problems:
        _, _, affected = project.changed_files(pr, assessment)
        if affected != json.loads(args.plans):
            assessment.block("affected plan approvals changed")
    if assessment.problems:
        raise ReadError("not ready: " + "; ".join(assessment.problems))
    if assessment.judge or args.require_judge:
        rounds = [r for r in assessment.show.get("judge_rounds", [])
                  if r.get("handoff_id") == args.handoff or r.get("current") is True]
        if not rounds or rounds[-1].get("sealed"):
            raise ReadError("the merge judge has no revealed call on this hand-off")
        verdict = rounds[-1].get("verdict")
        if verdict != "MERGE":
            raise ReadError("the merge judge says " + (verdict or "nothing yet"))
    print("Readiness rechecked")
    return 0


def visible_events(project, events):
    return [event for event in events if not any(
        re.search(r"(?<![\w-])" + re.escape(task) + r"(?![\w-])", event) for task in project.ignore)]


class Watch:
    """Persist observations and undelivered events before reporting them."""
    def __init__(self, project):
        self.project = project
        self.path = project.directory / "watch.json"
        self.data = load_json(self.path, {"cursor": None, "holds": None, "busy": {},
                                         "approved": {}, "allowed": {}, "events": [], "low": {}})
        for kind in ("approved", "allowed"):
            for task in project.ignore:
                self.data[kind].pop(task, None)
        self.data["events"] = visible_events(project, self.data["events"])
        self.failures = 0
        self.errors = []
        self.poll = float(os.environ.get("ORCH_POLL", "15"))
        self.approval_wait = float(os.environ.get("ORCH_APPROVAL_WAIT", "300"))
        self.allowance_wait = float(os.environ.get("ORCH_ALLOWANCE_WAIT", "150"))

    def persist(self):
        save(self.path, json.dumps(self.data, indent=2) + "\n")

    def event(self, message):
        self.data["events"].append(message)

    def observe_loops(self, running):
        busy = self.data["busy"]
        for tree, loop in running.items():
            # The wrapper can outlive the Python loop by a reading. Retain
            # the last log for the eventual report, but never a stale PID.
            busy[tree] = {**busy.get(tree, {}), **loop, "absent": 0}
            if "pid" not in loop:
                busy[tree].pop("pid", None)
        if not busy:
            return
        common = read("git", "rev-parse", "--path-format=absolute", "--git-common-dir", cwd=self.project.root)
        for tree, loop in busy.items():
            try:
                if (read("git", "rev-parse", "--show-toplevel", cwd=tree) == tree
                        and read("git", "rev-parse", "--path-format=absolute", "--git-common-dir", cwd=tree) == common):
                    loop["head"] = read("git", "rev-parse", "HEAD", cwd=tree)
            except ReadError:
                pass  # Keep the last readable head if the worktree disappears.
        gone = []
        for tree in set(busy) - set(running):
            busy[tree]["absent"] += 1
            if busy[tree]["absent"] >= 3:
                gone.append(tree)
        if not gone:
            return
        prs = self.project.prs() if any(busy[tree].get("head") for tree in gone) else []
        for tree in gone:
            loop = busy[tree]
            # Match the stopped worktree's PR, including an unhanded-off PR.
            head = loop.get("head")
            pending = any(pr["headRefOid"] == head and self.project.task(pr["url"]).get("task") not in self.project.ignore
                          and ((not pr["isDraft"] and not pr["statusCheckRollup"])
                               or ci(self.project.checks(pr)) in {"running", "unknown"}) for pr in prs)
            if pending:
                continue
            line, age = last_log(loop)
            note = "" if head else "; couldn't identify the loop's PR (no readable head)"
            self.event(f"loop ended in {Path(tree).name} ({loop['epic']}): {line} ({age}){note}")
            del busy[tree]

    def decisions(self, now):
        project = self.project
        prefix = ("SELECT p.rowid AS seq, p.id, p.kind, p.subject_id AS subject, p.decided_at AS at, "
                  "i.parent_id AS epic, json_extract(p.binding_json,'$.handoff_id') AS handoff "
                  "FROM person_decisions p JOIN issues i ON i.id=p.subject_id ")
        if self.data["cursor"] is None or self.data["holds"] is None:
            # On the first watch, begin at the current ledger and recover
            # approvals for tasks still in review. Later starts use the saved
            # rowid (the projection's ordering, including same-second writes).
            positions = project.query("SELECT (SELECT coalesce(max(rowid),0) FROM person_decisions) AS cursor, "
                                      "(SELECT coalesce(max(rowid),0) FROM merge_holds) AS holds")[0]
            if self.data["cursor"] is None:
                self.data.update(cursor=positions["cursor"], recover=True)
            if self.data["holds"] is None:
                self.data["holds"] = positions["holds"]
        cursor = self.data["cursor"]
        rows = []
        if self.data.get("recover"):
            self.persist()  # Keep both starting positions even if recovery fails.
            rows = project.query(prefix + f"WHERE p.rowid<={int(cursor)} AND p.kind='approve' AND i.status='in_review' "
                                 "AND p.rowid=(SELECT max(x.rowid) FROM person_decisions x "
                                 f"WHERE x.rowid<={int(cursor)} AND x.kind='approve' AND x.subject_id=p.subject_id) ORDER BY p.rowid")
        rows += project.query(prefix + f"WHERE p.rowid>{int(cursor)} ORDER BY p.rowid")
        for row in rows:
            cursor = max(cursor, row["seq"])
            subject = row["subject"]
            if subject in project.ignore:
                continue
            if row["kind"] == "approve":
                self.data["approved"][subject] = {"id": row["id"], "handoff": row["handoff"], "since": now}
            elif row["kind"] == "rework-allowance":
                self.data["allowed"][subject] = {"since": now}
            else:
                self.event(f"decision {row['kind']} on {subject} ({row['id']})")
        self.data["cursor"] = cursor
        self.data.pop("recover", None)
        holds = project.query("SELECT m.rowid AS seq, m.id, h.task_id AS task FROM merge_holds m "
                              "JOIN handoffs h ON h.id=m.handoff_id "
                              f"WHERE m.rowid>{int(self.data['holds'])} ORDER BY m.rowid")
        for hold in holds:
            self.data["holds"] = hold["seq"]
            if hold["task"] not in project.ignore:
                self.event(f"person placed a merge hold on {hold['task']} ({hold['id']})")

    def observe_decisions(self, now):
        self.decisions(now)
        for task, allowance in list(self.data["allowed"].items()):
            # A linked builder hold records this task being picked up, even
            # if its rework finished between two readings.
            resumed = self.project.query("SELECT h.id FROM holds h JOIN holds previous ON previous.id=h.replaces_hold_id "
                                         f"WHERE h.task_id={sql_text(task)} AND previous.rework_at IS NOT NULL "
                                         "AND h.since >= (SELECT max(decided_at) FROM person_decisions "
                                         f"WHERE kind='rework-allowance' AND subject_id={sql_text(task)}) LIMIT 1")
            if resumed:
                del self.data["allowed"][task]
            elif now - allowance["since"] >= self.allowance_wait:
                self.event(f"rework allowed on {task}, and no loop has picked it up")
                del self.data["allowed"][task]
        for task, approval in list(self.data["approved"].items()):
            self.observe_approval(task, approval, now)

    def observe_approval(self, task, approval, now):
        project = self.project
        handoff = approval["handoff"]
        rows = project.query("SELECT json_extract(record_json,'$.pr') AS pr, "
                             "json_extract(record_json,'$.head') AS head, id FROM handoffs "
                             f"WHERE task_id={sql_text(task)} ORDER BY rowid DESC LIMIT 1")
        if not rows or rows[0]["id"] != handoff:
            self.event(f"{task} approved ({approval['id']}) but its hand-off moved or is missing")
        else:
            pr = project.gh("pr", "view", rows[0]["pr"], "--json", "number,state,mergeCommit,headRefOid,baseRefName")
            if pr["headRefOid"] != rows[0]["head"] or pr["baseRefName"] != project.default:
                self.event(f"{task} approved ({approval['id']}) but its PR changed")
            elif pr["state"] == "MERGED":
                commit = (pr["mergeCommit"] or {}).get("oid")
                runs = project.runs(commit) if commit else []
                if not any(run["event"] == "push" for run in runs) or any(run["status"] != "completed" for run in runs):
                    return
                conclusions = ", ".join(sorted({run["conclusion"] for run in runs}))
                self.event(f"#{pr['number']} ({task}) approved and merged as {commit[:8]}; {project.default} CI: {conclusions}")
            elif pr["state"] == "OPEN":
                if not approval.get("warned") and now - approval["since"] >= self.approval_wait:
                    self.event(f"{task} approved ({approval['id']}) but its PR is open, not merged")
                    approval["warned"] = True
                return
            else:
                self.event(f"{task} approved ({approval['id']}) but its PR is {pr['state'].lower()}, not merged")
        del self.data["approved"][task]

    def poll_once(self):
        now = time.time()
        running = self.project.loops()
        errors = []
        for observe, arguments in ((self.observe_decisions, (now,)), (self.observe_loops, (running,))):
            try:
                observe(*arguments)
            except ReadError as error:
                errors.append(str(error))
        # Preserve successful reads already made even if another read failed.
        self.errors = errors
        self.failures = self.failures + 1 if errors else 0
        if self.failures >= 4:
            self.event("watch couldn't complete its reads: " + "; ".join(errors))
        _, warnings = self.project.resources()
        low = self.data["low"]
        for key in set(low) - warnings.keys():
            del low[key]
        for key, warning in warnings.items():
            entry = low.setdefault(key, {"readings": 0, "warned": 0})
            entry["readings"] += 1
            if entry["readings"] >= 5 and now - entry["warned"] >= 7200:
                self.event(warning)
                entry["warned"] = now
        self.persist()

    def run(self, hours):
        end = time.monotonic() + hours * 3600
        max_reads = int(os.environ.get("ORCH_WAIT", "0"))
        reads = 0
        while True:
            if self.data["events"]:
                for event in self.data["events"]:
                    print("* " + event, flush=True)
                # A crash between recording and printing can repeat a report,
                # but cannot lose it. Acknowledge only after displaying it.
                state(self.project, include_watch=False)
                sys.stdout.flush()
                self.data["last_report"] = self.data["events"]
                self.data["events"] = []
                self.persist()
                return
            if time.monotonic() >= end or (max_reads and reads >= max_reads):
                if self.errors:
                    raise ReadError("watch ended with failed reads: " + "; ".join(self.errors))
                print(f"nothing needed you during this watch ({reads} readings)")
                return
            self.poll_once()
            reads += 1
            if not self.data["events"]:
                time.sleep(min(self.poll, max(0, end - time.monotonic())))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("state", help="one-screen summary of the project")
    report = commands.add_parser("ready", help="check a PR and optionally write its gated merge line")
    report.add_argument("pr", type=int)
    report.add_argument("--reason")
    report.add_argument("--epic-reason")
    report.add_argument("--no-body", action="store_true")
    check = commands.add_parser("check", help="read-only recheck for a saved merge line")
    check.add_argument("pr", type=int)
    for name in ("task", "handoff", "head", "repo", "base", "tree", "plans"):
        check.add_argument(name)
    check.add_argument("--require-judge", action="store_true")
    watcher = commands.add_parser("watch", help="wait for an event needing the orchestrator")
    watcher.add_argument("hours", type=float, nargs="?", default=14)
    args = parser.parse_args()
    # As with the other orchestration scripts, use the actual checkout rather
    # than an inherited Git override. Git reads must not refresh the index.
    for key in list(os.environ):
        if key.startswith("GIT_"):
            del os.environ[key]
    os.environ["GIT_OPTIONAL_LOCKS"] = "0"
    try:
        project = Project()
        if args.command == "state":
            state(project)
        elif args.command == "ready":
            return ready(project, args)
        elif args.command == "check":
            return check_saved_line(project, args)
        else:
            if not math.isfinite(args.hours) or args.hours <= 0:
                parser.error("watch hours must be positive and finite")
            # Only one watcher may advance a project's saved position.
            import fcntl
            project.directory.mkdir(parents=True, exist_ok=True)
            with (project.directory / "watch.lock").open("a") as lock:
                try:
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    raise ReadError("a watcher is already running for this project") from None
                Watch(project).run(args.hours)
    except ReadError as error:
        print(f"Stopped: {error}", file=sys.stderr)
        return 1
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError):
        # Never include unfiltered fid output in an error or traceback.
        print("Stopped: couldn't read a required value or local file", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
