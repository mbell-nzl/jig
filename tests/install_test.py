#!/usr/bin/env python3
"""Exercise the public installer against disposable git repositories."""

import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import tomllib
import unittest


ROOT = Path(__file__).resolve().parents[1]


def snapshot(root, timestamps=False):
    result = {}
    for path in sorted(root.rglob("*")):
        if ".git" in path.relative_to(root).parts:
            continue
        info = path.lstat()
        content = (os.readlink(path) if path.is_symlink() else
                   path.read_bytes() if path.is_file() else None)
        result[str(path.relative_to(root))] = (
            stat.S_IMODE(info.st_mode), info.st_mtime_ns if timestamps else None, content)
    return result


class InstallTest(unittest.TestCase):
    def setUp(self):
        self.addCleanup(os.umask, os.umask(0o022))
        self.tmp = tempfile.TemporaryDirectory(prefix="jig install ")
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.env = {key: value for key, value in os.environ.items()
                    if not key.startswith("GIT_")}
        self.env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull,
                        GIT_CONFIG_NOSYSTEM="1")
        self.kit = self.repo("kit")
        for entry in self.git(ROOT, "ls-files", "-s", "-z", "--",
                              "skills", "agents", "loops").split("\0"):
            if entry:
                metadata, name = entry.split("\t", 1)
                target = self.kit / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / name, target, follow_symlinks=False)
                if not target.is_symlink():
                    target.chmod(0o755 if metadata.split()[0] == "100755" else 0o644)
        if (ROOT / "install.sh").exists():
            shutil.copy2(ROOT / "install.sh", self.kit / "install.sh")
        self.commit(self.kit)
        self.project = self.repo("project")

    def git(self, repo, *args):
        return subprocess.check_output(
            ["git", "-C", str(repo), *args], env=self.env, text=True).strip()

    def repo(self, name):
        repo = self.base / name
        repo.mkdir()
        self.git(repo, "-c", "init.defaultBranch=main", "init", "-q")
        (repo / "README.md").write_text("Project owned.\n")
        self.commit(repo)
        return repo

    def commit(self, repo):
        self.git(repo, "add", "--all")
        self.git(repo, "-c", "user.name=Mark", "-c", "user.email=",
                 "-c", "commit.gpgSign=false", "-c", "core.hooksPath=/dev/null",
                 "commit", "-qm", "Fixture")

    def install(self, project=None, *args, env=None, cwd=None, umask=-1):
        return subprocess.run(["sh", str(self.kit / "install.sh"),
                               str(project or self.project), *args],
                              cwd=cwd or self.base, env=env or self.env, text=True,
                              capture_output=True, umask=umask)

    def instrumented_install(self, code, project=None):
        runner = code + r'''
script = Path(sys.argv[1]).read_text().split("<<'PY'\n", 1)[1].rsplit("\nPY", 1)[0]
exec(compile(script, sys.argv[1], "exec"))
'''
        return subprocess.run([sys.executable, "-I", "-c", runner,
                               str(self.kit / "install.sh"), str(project or self.project)],
                              cwd=self.base, env=self.env, capture_output=True, text=True)

    def assert_refused_unchanged(self, project=None, *, env=None):
        project = project or self.project
        before = snapshot(project, timestamps=True)
        result = self.install(project, env=env)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("jig:", result.stderr)
        self.assertEqual(before, snapshot(project, timestamps=True))
        return result

    def test_fresh_install_copies_whole_skills_links_reviewer_loop_and_version(self):
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stderr)
        for source in (self.kit / "skills").iterdir():
            target = self.project / ".agents/skills" / source.name
            self.assertEqual(snapshot(source), snapshot(target), source.name)
            link = self.project / ".claude/skills" / source.name
            self.assertTrue(link.is_symlink(), str(link))
            self.assertEqual(os.readlink(link), "../../.agents/skills/" + source.name)
            self.assertEqual(link.resolve(), target)
        self.assertEqual(snapshot(self.kit / "loops"), snapshot(self.project / "loops"))
        claude = (self.project / ".claude/agents/reviewer.md").read_text()
        self.assertTrue(claude.startswith("---\nname: reviewer\n"))
        self.assertIn(".agents/skills/review-<name>/SKILL.md", claude)
        self.assertIn("# Reviewer\n", claude)
        codex = tomllib.loads((self.project / ".codex/agents/reviewer.toml").read_text())
        self.assertEqual(set(codex), {"name", "description", "developer_instructions"})
        self.assertEqual(codex["name"], "reviewer")
        self.assertEqual(codex["description"], claude.split("description: ", 1)[1].splitlines()[0])
        self.assertEqual(codex["developer_instructions"], claude.split("\n---\n", 1)[1])
        self.assertIn(".agents/skills/review-<name>/SKILL.md", codex["developer_instructions"])
        self.assertEqual((self.project / ".kit-version").read_text(),
                         self.git(self.kit, "rev-parse", "HEAD") + "\n")
        self.assertEqual((self.project / "README.md").read_text(), "Project owned.\n")

    def test_second_run_after_commit_changes_no_contents_modes_or_timestamps(self):
        self.assertEqual(self.install().returncode, 0)
        self.commit(self.project)
        before = snapshot(self.project, timestamps=True)
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(before, snapshot(self.project, timestamps=True))
        self.assertEqual(self.git(self.project, "status", "--porcelain"), "")

    def test_failed_first_loop_copy_leaves_no_loop_and_retry_copies_it_whole(self):
        (self.kit / "loops/large.bin").write_bytes(b"x" * 131072)
        self.commit(self.kit)
        # Apply a real file-size limit only at the destination copy boundary;
        # committed source blobs must be read before the fault.
        limited_copy = r'''
from pathlib import Path
import resource
import shutil
import signal
import sys

original = shutil.copytree
project = Path(sys.argv[2])
def copytree(source, destination, *args, **kwargs):
    if Path(source).name != "loops" or project not in Path(destination).parents:
        return original(source, destination, *args, **kwargs)
    limits = resource.getrlimit(resource.RLIMIT_FSIZE)
    signal.signal(signal.SIGXFSZ, signal.SIG_IGN)
    resource.setrlimit(resource.RLIMIT_FSIZE, (65536, limits[1]))
    try:
        return original(source, destination, *args, **kwargs)
    finally:
        resource.setrlimit(resource.RLIMIT_FSIZE, limits)
shutil.copytree = copytree
'''
        for fresh in (True, False):
            with self.subTest(fresh=fresh):
                project = self.project if fresh else self.repo("previous-install")
                if not fresh:
                    self.assertEqual(self.install(project).returncode, 0)
                    self.commit(project)
                    shutil.rmtree(project / "loops")
                    self.commit(project)
                before = snapshot(project, timestamps=True)
                result = self.instrumented_install(limited_copy, project)
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertIn("File too large", result.stderr)
                self.assertEqual(snapshot(project, timestamps=True), before)
                self.assertEqual(self.git(project, "status", "--porcelain"), "")
                result = self.install(project)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(snapshot(project / "loops"), snapshot(self.kit / "loops"))
                self.assertTrue((project / ".agents/skills/diagnose/SKILL.md").is_file())
                self.assertTrue((project / ".claude/skills/diagnose").is_symlink())
                self.assertTrue((project / ".codex/agents/reviewer.toml").is_file())
                self.assertEqual((project / ".kit-version").read_text(),
                                 self.git(self.kit, "rev-parse", "HEAD") + "\n")

    def test_existing_version_is_compared_as_bytes(self):
        (self.project / ".kit-version").write_bytes("old version\n".encode("utf-16"))
        self.commit(self.project)
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.project / ".kit-version").read_bytes(),
                         (self.git(self.kit, "rev-parse", "HEAD") + "\n").encode())

    def test_late_rendered_file_failure_publishes_nothing(self):
        fault = r'''
from pathlib import Path
import sys

original = Path.write_bytes
project = Path(sys.argv[2])
def write_bytes(path, data):
    if path.name == ".kit-version" and project in path.parents:
        raise OSError("injected version write failure")
    return original(path, data)
Path.write_bytes = write_bytes
'''
        before = snapshot(self.project, timestamps=True)
        result = self.instrumented_install(fault)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("injected version write failure", result.stderr)
        self.assertEqual(snapshot(self.project, timestamps=True), before)
        self.assertEqual(self.git(self.project, "status", "--porcelain"), "")
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_loop_created_after_staging_is_left_alone(self):
        race = r'''
from pathlib import Path
import shutil
import sys

original = shutil.copytree
project = Path(sys.argv[2])
def copytree(source, destination, *args, **kwargs):
    result = original(source, destination, *args, **kwargs)
    if Path(source).name == "loops" and project in Path(destination).parents:
        (project / "loops").mkdir()
        (project / "loops/local.md").write_text("Created during staging.\n")
    return result
shutil.copytree = copytree
'''
        result = self.instrumented_install(race)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(snapshot(self.project / "loops"),
                         {"local.md": (0o644, None, b"Created during staging.\n")})

    def test_parents_created_after_staging_keep_their_contents(self):
        race = r'''
from pathlib import Path
import shutil
import sys

original = shutil.copytree
project = Path(sys.argv[2])
def copytree(source, destination, *args, **kwargs):
    result = original(source, destination, *args, **kwargs)
    if Path(source).name == "loops" and project in Path(destination).parents:
        for name in (".agents/skills", ".claude/skills", ".claude/agents", ".codex/agents"):
            parent = project / name
            parent.mkdir(parents=True)
            (parent / "keep").write_text("Created during staging.\n")
    return result
shutil.copytree = copytree
'''
        result = self.instrumented_install(race)
        self.assertEqual(result.returncode, 0, result.stderr)
        for name in (".agents/skills", ".claude/skills", ".claude/agents", ".codex/agents"):
            self.assertEqual((self.project / name / "keep").read_text(),
                             "Created during staging.\n")
        self.assertEqual(snapshot(self.project / ".agents/skills/diagnose"),
                         snapshot(self.kit / "skills/diagnose"))
        self.assertTrue((self.project / ".claude/skills/diagnose").is_symlink())
        self.assertTrue((self.project / ".claude/agents/reviewer.md").is_file())
        self.assertTrue((self.project / ".codex/agents/reviewer.toml").is_file())

    def test_codex_instructions_preserve_quotes_backslashes_and_unicode(self):
        source = self.kit / "agents/reviewer/AGENT.md"
        text = source.read_text() + '\nExample: """quoted""", \\n, café.\n'
        source.write_text(text)
        self.commit(self.kit)
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stderr)
        codex = tomllib.loads((self.project / ".codex/agents/reviewer.toml").read_text())
        self.assertEqual(codex["developer_instructions"], text.split("\n---\n", 1)[1])

    def test_uncommitted_first_install_refuses_repeat_without_changes(self):
        self.assertEqual(self.install().returncode, 0)
        self.assert_refused_unchanged()

    def test_existing_loop_and_unmanaged_skills_are_left_even_when_dirty(self):
        owned = ("loops", ".agents/skills/project-skill", ".claude/skills/v1-skill",
                 ".claude/agents/project-reviewer", ".codex/agents/project-reviewer")
        for folder in owned:
            target = self.project / folder
            target.mkdir(parents=True)
            (target / "keep").write_text("uncommitted, project owned\n")
        before = {folder: snapshot(self.project / folder, True) for folder in owned}
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stderr)
        for folder in owned:
            self.assertEqual(snapshot(self.project / folder, True), before[folder])

    def test_committed_v1_diagnose_folders_are_replaced_whole(self):
        for folder in (".agents/skills/diagnose", ".claude/skills/diagnose"):
            target = self.project / folder
            target.mkdir(parents=True)
            (target / "old.md").write_text("V1\n")
        self.commit(self.project)
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((self.project / ".agents/skills/diagnose/old.md").exists())
        self.assertTrue((self.project / ".claude/skills/diagnose").is_symlink())
        self.assertEqual(snapshot(self.kit / "skills/diagnose"),
                         snapshot(self.project / ".agents/skills/diagnose"))

    def test_managed_changes_refuse_before_any_write(self):
        for index, name in enumerate((".agents/skills/diagnose/SKILL.md",
                                      ".claude/skills/diagnose", ".kit-version",
                                      ".claude/agents/reviewer.md",
                                      ".codex/agents/reviewer.toml")):
            for staged in (False, True):
                with self.subTest(path=name, staged=staged):
                    project = self.repo("dirty-" + str(index) + str(staged))
                    self.assertEqual(self.install(project).returncode, 0)
                    self.commit(project)
                    target = project / name
                    if target.is_symlink():
                        target.unlink()
                    target.write_text("uncommitted edit\n")
                    if staged:
                        self.git(project, "add", "--all")
                    self.assert_refused_unchanged(project)

    def test_untracked_and_ignored_managed_files_refuse(self):
        for ignored in (False, True):
            with self.subTest(ignored=ignored):
                project = self.repo("untracked-" + str(ignored))
                if ignored:
                    (project / ".gitignore").write_text(".agents/\n")
                    self.commit(project)
                target = project / ".agents/skills/diagnose"
                target.mkdir(parents=True)
                (target / "notes").write_text("not committed\n")
                result = self.assert_refused_unchanged(project)
                self.assertIn("!! " if ignored else "?? ", result.stderr)
                self.assertIn(".agents/skills/diagnose", result.stderr)

    def test_project_index_flags_refuse_before_overwriting_hidden_edits(self):
        for flag in ("--assume-unchanged", "--skip-worktree"):
            for index, name in enumerate((".agents/skills/diagnose/SKILL.md",
                                          ".claude/skills/diagnose", ".kit-version",
                                          ".claude/agents/reviewer.md",
                                          ".codex/agents/reviewer.toml")):
                with self.subTest(flag=flag, path=name):
                    project = self.repo("flag-" + flag + str(index))
                    self.assertEqual(self.install(project).returncode, 0)
                    self.commit(project)
                    self.git(project, "update-index", flag, name)
                    result = self.assert_refused_unchanged(project)
                    self.assertIn(name, result.stderr)
                    target = project / name
                    if target.is_symlink():
                        target.unlink()
                        target.symlink_to("hidden-project-link")
                    else:
                        target.write_text("Hidden project edit.\n")
                    self.assertEqual(self.git(project, "status", "--porcelain"), "")
                    result = self.assert_refused_unchanged(project)
                    self.assertIn(name, result.stderr)

    def test_nested_repositories_refuse_and_preserve_hidden_edits(self):
        for index, name in enumerate((".agents", ".agents/skills/diagnose",
                                      ".agents/skills/diagnose/notes")):
            with self.subTest(path=name):
                project = self.repo("nested-" + str(index))
                nested = project / name
                nested.mkdir(parents=True)
                self.git(nested, "init", "-q", "--template=")
                tracked = nested / ("local.md" if name.endswith("notes") else
                                    "skills/diagnose/SKILL.md" if name == ".agents" else
                                    "SKILL.md")
                tracked.parent.mkdir(parents=True, exist_ok=True)
                tracked.write_text("Nested committed content.\n")
                self.commit(nested)
                self.git(project, "config", "advice.addEmbeddedRepo", "false")
                self.commit(project)
                self.git(project, "config", "diff.ignoreSubmodules", "all")
                tracked.write_text("Hidden nested edit.\n")
                self.assertEqual(self.git(project, "status", "--porcelain"), "")
                result = self.assert_refused_unchanged(project)
                self.assertIn("repository", result.stderr)
                self.assertIn(name, result.stderr)
                self.assertEqual(tracked.read_text(), "Hidden nested edit.\n")

    def test_directory_traversal_errors_refuse_without_changes(self):
        blocked = self.project / ".agents/skills/diagnose/blocked"
        blocked.mkdir(parents=True)
        (blocked / "local.md").write_text("Must survive an unreadable folder.\n")
        self.commit(self.project)
        fault = r'''
from pathlib import Path
import os
import sys

original = os.scandir
blocked = Path(sys.argv[2]) / ".agents/skills/diagnose/blocked"
def scandir(path):
    if Path(path) == blocked:
        raise PermissionError("injected traversal error: " + str(path))
    return original(path)
os.scandir = scandir
'''
        before = snapshot(self.project, timestamps=True)
        result = self.instrumented_install(fault)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("injected traversal error", result.stderr)
        self.assertEqual(snapshot(self.project, timestamps=True), before)

    def test_uninitialised_gitlinks_at_above_and_below_managed_paths_refuse(self):
        for index, name in enumerate((".agents", ".agents/skills/diagnose",
                                      ".agents/skills/diagnose/notes",
                                      ".claude", ".claude/skills/diagnose",
                                      ".codex/agents", ".codex/agents/reviewer.toml",
                                      ".kit-version", "loops")):
            with self.subTest(path=name):
                project = self.repo("gitlink-" + str(index))
                self.git(project, "update-index", "--add", "--cacheinfo",
                         "160000," + self.git(self.kit, "rev-parse", "HEAD") + "," + name)
                self.git(project, "-c", "user.name=Mark", "-c", "user.email=",
                         "-c", "commit.gpgSign=false", "-c", "core.hooksPath=/dev/null",
                         "commit", "-qm", "Uninitialised gitlink")
                if name == "loops":
                    result = self.assert_refused_unchanged(project)
                    self.assertIn("gitlink", result.stderr)
                local = project / (".agents/skills/diagnose/local.md" if name == ".agents"
                                   else name + "/local.md")
                local.parent.mkdir(parents=True)
                local.write_text("Hidden by an uninitialised gitlink.\n")
                self.git(project, "config", "diff.ignoreSubmodules", "all")
                self.assertEqual(self.git(project, "status", "--porcelain"), "")
                if name == "loops":
                    # An existing loop is project owned, even as a gitlink.
                    result = self.install(project)
                    self.assertEqual(result.returncode, 0, result.stderr)
                else:
                    result = self.assert_refused_unchanged(project)
                    self.assertIn("gitlink", result.stderr)
                    self.assertIn(name, result.stderr)
                self.assertEqual(local.read_text(), "Hidden by an uninitialised gitlink.\n")

    def test_deleted_managed_file_refuses(self):
        self.assertEqual(self.install().returncode, 0)
        self.commit(self.project)
        (self.project / ".codex/agents/reviewer.toml").unlink()
        self.assert_refused_unchanged()

    def test_ignored_new_skill_can_be_force_staged_and_committed_for_review(self):
        (self.project / ".gitignore").write_text("build/\n")
        self.commit(self.project)
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.project / ".agents/skills/build/SKILL.md").is_file())
        self.assert_refused_unchanged()
        self.git(self.project, "add", "-f", ".agents/skills/build")
        self.assertIn(".agents/skills/build/SKILL.md",
                      self.git(self.project, "diff", "--cached", "--name-only"))
        self.commit(self.project)
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.git(self.project, "status", "--porcelain"), "")

    def test_dirty_kit_skills_agents_and_loops_refuse(self):
        for name in ("skills/diagnose/SKILL.md", "agents/reviewer/AGENT.md", "loops/loop.py"):
            for staged in (False, True):
                with self.subTest(path=name, staged=staged):
                    target = self.kit / name
                    original = target.read_bytes()
                    target.write_bytes(original + b"\nUncommitted.\n")
                    if staged:
                        self.git(self.kit, "add", "--all")
                    result = self.assert_refused_unchanged()
                    self.assertIn("jig's skills/", result.stderr)
                    target.write_bytes(original)
                    self.git(self.kit, "add", "--all")

    def test_untracked_kit_content_refuses_but_readme_edits_are_allowed(self):
        target = self.kit / "skills/diagnose/untracked"
        target.write_text("would not match recorded commit\n")
        self.assert_refused_unchanged()
        target.unlink()
        (self.kit / "README.md").write_text("not copied\n")
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_ignored_kit_files_are_not_copied_and_do_not_refuse(self):
        (self.kit / ".gitignore").write_text("cache.bin\n")
        self.commit(self.kit)
        (self.kit / "skills/diagnose/cache.bin").write_text("ignored cache\n")
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((self.project / ".agents/skills/diagnose/cache.bin").exists())

    def test_loop_ignores_working_cache_and_hidden_tracked_edit(self):
        expected = snapshot(self.kit / "loops")
        (self.kit / ".gitignore").write_text("cache.bin\n")
        self.commit(self.kit)
        (self.kit / "loops/cache.bin").write_bytes(b"ignored loop cache\n")
        self.git(self.kit, "update-index", "--skip-worktree", "loops/loop.py")
        (self.kit / "loops/loop.py").write_text("Hidden loop edit.\n")
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(snapshot(self.project / "loops"), expected)

    def test_local_archive_settings_do_not_change_installed_bytes(self):
        expected_skill = snapshot(self.kit / "skills/diagnose")
        expected_loop = snapshot(self.kit / "loops")
        reviewer = (self.kit / "agents/reviewer/AGENT.md").read_bytes()
        self.git(self.kit, "config", "core.autocrlf", "true")
        (self.kit / ".git/info/attributes").write_text(
            "skills/diagnose/SKILL.md export-ignore\n")
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(snapshot(self.project / ".agents/skills/diagnose"), expected_skill)
        self.assertEqual(snapshot(self.project / "loops"), expected_loop)
        self.assertEqual((self.project / ".claude/agents/reviewer.md").read_bytes(), reviewer)

    def test_replace_objects_cannot_change_installed_commit_bytes(self):
        name = "skills/diagnose/SKILL.md"
        original = (self.kit / name).read_bytes()
        replacement = self.base / "replacement"
        replacement.write_bytes(original + b"\nReplacement object.\n")
        replacement_oid = self.git(self.kit, "hash-object", "-w", str(replacement))
        self.git(self.kit, "update-index", "--assume-unchanged", name)
        self.git(self.kit, "replace", self.git(self.kit, "rev-parse", "HEAD:" + name),
                 replacement_oid)
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.project / ".agents" / name).read_bytes(), original)

    def test_symlink_skill_roots_are_skipped_and_inner_links_stay_links(self):
        outside = self.base / "outside"
        outside.mkdir()
        (outside / "local.md").write_text("Outside the commit.\n")
        (self.kit / "skills/outside").symlink_to(outside, target_is_directory=True)
        (self.kit / "skills/diagnose/inner-link").symlink_to(outside, target_is_directory=True)
        self.commit(self.kit)
        before = snapshot(outside, timestamps=True)
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(os.path.lexists(self.project / ".agents/skills/outside"))
        self.assertFalse(os.path.lexists(self.project / ".claude/skills/outside"))
        inner = self.project / ".agents/skills/diagnose/inner-link"
        self.assertTrue(inner.is_symlink())
        self.assertEqual(os.readlink(inner), str(outside))
        self.assertEqual(snapshot(outside, timestamps=True), before)

    def test_symlinked_reviewer_and_loop_sources_refuse_without_changes(self):
        for index, name in enumerate(("agents", "agents/reviewer", "agents/reviewer/AGENT.md",
                                      "loops")):
            with self.subTest(path=name):
                source = self.kit / name
                outside = self.base / ("source-" + str(index))
                source.rename(outside)
                source.symlink_to(outside, target_is_directory=outside.is_dir())
                self.commit(self.kit)
                try:
                    result = self.assert_refused_unchanged()
                    self.assertIn("loop source" if name == "loops" else "reviewer source",
                                  result.stderr)
                finally:
                    source.unlink()
                    outside.rename(source)
                    self.commit(self.kit)

    def test_git_file_modes_and_symlinks_do_not_depend_on_umask(self):
        data = self.kit / "skills/diagnose/mode-data"
        data.write_bytes(b"committed bytes\x00\xff\n")
        data.chmod(0o664)
        executable = self.kit / "skills/diagnose/mode-script"
        executable.write_text("#!/bin/sh\nexit 0\n")
        executable.chmod(0o775)
        (self.kit / "skills/diagnose/mode-link").symlink_to("mode-data")
        self.commit(self.kit)
        for mask in (0o000, 0o077, 0o777):
            with self.subTest(umask=oct(mask)):
                project = self.repo("umask-" + str(mask))
                result = self.install(project, umask=mask)
                self.assertEqual(result.returncode, 0, result.stderr)
                target = project / ".agents/skills/diagnose"
                self.assertEqual((target / "mode-data").read_bytes(), data.read_bytes())
                self.assertEqual(stat.S_IMODE((target / "mode-data").stat().st_mode), 0o644)
                self.assertEqual(stat.S_IMODE((target / "mode-script").stat().st_mode), 0o755)
                self.assertTrue((target / "mode-link").is_symlink())
                self.assertEqual(os.readlink(target / "mode-link"), "mode-data")

    def test_source_gitlink_mode_refuses_without_project_changes(self):
        self.git(self.kit, "update-index", "--add", "--cacheinfo",
                 "160000," + self.git(self.kit, "rev-parse", "HEAD") + ",skills/gitlink")
        self.git(self.kit, "-c", "user.name=Mark", "-c", "user.email=",
                 "-c", "commit.gpgSign=false", "-c", "core.hooksPath=/dev/null",
                 "commit", "-qm", "Source gitlink")
        self.git(self.kit, "config", "diff.ignoreSubmodules", "all")
        result = self.assert_refused_unchanged()
        self.assertIn("160000", result.stderr)

    def test_empty_untracked_kit_folder_leaves_project_skill_untouched(self):
        (self.kit / "skills/zoom-out").mkdir()
        for name in (".agents/skills/zoom-out", ".claude/skills/zoom-out"):
            target = self.project / name
            target.mkdir(parents=True)
            (target / "SKILL.md").write_text("Project owned.\n")
        self.commit(self.project)
        before = {name: snapshot(self.project / name, True)
                  for name in (".agents/skills/zoom-out", ".claude/skills/zoom-out")}
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stderr)
        for name, content in before.items():
            self.assertFalse((self.project / name).is_symlink())
            self.assertEqual(snapshot(self.project / name, True), content)

    def test_hidden_kit_edits_install_committed_content(self):
        for index, (flag, name, destination) in enumerate((
                ("--assume-unchanged", "skills/diagnose/SKILL.md",
                 ".agents/skills/diagnose/SKILL.md"),
                ("--skip-worktree", "agents/reviewer/AGENT.md",
                 ".claude/agents/reviewer.md"))):
            with self.subTest(flag=flag):
                project = self.repo("hidden-source-" + str(index))
                target = self.kit / name
                original = target.read_bytes()
                self.git(self.kit, "update-index", flag, name)
                target.write_bytes(original + b"\nHidden edit.\n")
                result = self.install(project)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual((project / destination).read_bytes(), original)

    def test_newer_tag_updates_copies_version_and_removes_stale_skill_files(self):
        self.git(self.kit, "tag", "v0.0.1-previous")
        self.assertEqual(self.install().returncode, 0)
        stale = self.project / ".agents/skills/diagnose/stale.md"
        stale.write_text("committed local addition\n")
        self.commit(self.project)
        (self.kit / "skills/diagnose/SKILL.md").write_text("New skill revision.\n")
        extra = self.kit / "skills/new-skill"
        extra.mkdir()
        (extra / "SKILL.md").write_text("A newly added folder.\n")
        self.commit(self.kit)
        self.git(self.kit, "config", "tag.sort", "-version:refname")
        self.git(self.kit, "tag", "v9.8.7")
        self.git(self.kit, "tag", "v9.8.10")
        self.git(self.kit, "-c", "user.name=Mark", "-c", "user.email=",
                 "-c", "tag.gpgSign=false", "tag", "-am", "Fixture tag", "v9.8.8")
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(stale.exists())
        self.assertEqual((self.project / ".agents/skills/diagnose/SKILL.md").read_text(),
                         "New skill revision.\n")
        self.assertEqual((self.project / ".claude/skills/new-skill/SKILL.md").read_text(),
                         "A newly added folder.\n")
        self.assertEqual((self.project / ".kit-version").read_text(),
                         self.git(self.kit, "rev-parse", "HEAD") + "\nv9.8.10\nv9.8.7\nv9.8.8\n")

    def test_fixtures_and_installer_ignore_callers_global_git_config(self):
        config = self.base / "caller-config/git/config"
        config.parent.mkdir(parents=True)
        config.write_text("invalid git configuration\n")
        self.env["XDG_CONFIG_HOME"] = str(config.parents[1])
        self.assertTrue(self.git(self.kit, "rev-parse", "HEAD"))
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_symlinked_parent_refuses_without_touching_referent(self):
        outside = self.base / "outside"
        outside.mkdir()
        (outside / "keep").write_text("outside managed paths\n")
        (self.project / ".agents").symlink_to(outside, target_is_directory=True)
        self.commit(self.project)
        before = snapshot(outside, True)
        self.assert_refused_unchanged()
        self.assertEqual(snapshot(outside, True), before)

    def test_late_non_directory_parent_refuses_before_any_write(self):
        (self.project / ".codex").write_text("Project owned file.\n")
        self.commit(self.project)
        result = self.assert_refused_unchanged()
        self.assertIn(".codex", result.stderr)

    def test_committed_leaf_symlinks_are_replaced_without_writing_through_them(self):
        outside = self.base / "outside"
        outside.write_text("outside managed paths\n")
        for name in (".kit-version", ".claude/agents/reviewer.md", ".codex/agents/reviewer.toml"):
            target = self.project / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.symlink_to(outside)
        self.commit(self.project)
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(outside.read_text(), "outside managed paths\n")
        self.assertFalse((self.project / ".kit-version").is_symlink())

    def test_wrong_arguments_non_git_and_bare_repository_refuse(self):
        result = self.install(self.project, "extra")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("usage: install.sh <project>", result.stderr)
        result = subprocess.run(["sh", str(self.kit / "install.sh")],
                                env=self.env, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("usage: install.sh <project>", result.stderr)
        plain = self.base / "plain"
        plain.mkdir()
        missing = self.base / "missing"
        for project in (plain, missing):
            result = self.assert_refused_unchanged(project)
            self.assertIn("project must be a git work tree", result.stderr)
            self.assertIn("fatal:", result.stderr)
            self.assertNotIn("Traceback", result.stderr)
        bare = self.base / "bare"
        self.git(self.base, "init", "--bare", "-q", str(bare))
        result = self.assert_refused_unchanged(bare)
        self.assertIn("project must be a git work tree", result.stderr)

    def test_project_subdirectory_refuses_without_changes(self):
        subdirectory = self.project / "sub"
        subdirectory.mkdir()
        (subdirectory / "local.md").write_text("Project subdirectory.\n")
        self.commit(self.project)
        result = self.assert_refused_unchanged(subdirectory)
        self.assertIn("project must be the git work tree root", result.stderr)

    def test_refusals_leave_both_git_indexes_byte_identical(self):
        (self.project / ".kit-version").write_text("Committed project version.\n")
        self.commit(self.project)
        # Discard cached stat information so status would refresh either index
        # unless the installer disables Git's optional writes itself.
        for repo in (self.project, self.kit):
            self.git(repo, "read-tree", "HEAD")
        self.env["GIT_OPTIONAL_LOCKS"] = "1"
        (self.project / ".kit-version").write_text("Dirty project version.\n")
        indexes = {repo: (repo / ".git/index").read_bytes()
                   for repo in (self.project, self.kit)}
        self.assert_refused_unchanged()
        for repo, before in indexes.items():
            self.assertEqual((repo / ".git/index").read_bytes(), before, str(repo))

    def test_unrelated_non_utf8_index_filename_does_not_block_install(self):
        unrelated = self.project / os.fsdecode(b"unrelated-\xff")
        unrelated.write_bytes(b"Project owned.\n")
        self.commit(self.project)
        before = unrelated.stat()
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(unrelated.read_bytes(), b"Project owned.\n")
        self.assertEqual(unrelated.stat().st_mode, before.st_mode)
        self.assertEqual(unrelated.stat().st_mtime_ns, before.st_mtime_ns)
        self.assertEqual((self.project / ".kit-version").read_text(),
                         self.git(self.kit, "rev-parse", "HEAD") + "\n")

    def test_git_status_warnings_refuse_without_changes(self):
        for repo in (self.kit, self.project):
            with self.subTest(repository=repo.name):
                project = self.repo("warning-" + repo.name)
                warning_root = self.kit if repo == self.kit else project
                fault = r'''
from pathlib import Path
import subprocess
import sys

original = subprocess.run
warning_root = WARNING_ROOT
def run(command, *args, **kwargs):
    result = original(command, *args, **kwargs)
    if command[0] == "git" and "status" in command and str(warning_root) in command:
        result.stderr = b"warning: injected status warning\n"
    return result
subprocess.run = run
'''.replace("WARNING_ROOT", repr(str(warning_root)))
                before = snapshot(project, timestamps=True)
                result = self.instrumented_install(fault, project)
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertIn("warning: injected status warning", result.stderr)
                self.assertEqual(snapshot(project, timestamps=True), before)

    def test_other_git_failures_include_gits_error_message(self):
        (self.kit / ".git/HEAD").write_text("invalid HEAD\n")
        result = self.assert_refused_unchanged()
        self.assertIn("fatal:", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_project_python_module_cannot_run_inside_installer(self):
        (self.project / "json.py").write_text(
            'from pathlib import Path\nPath("python-ran").write_text("shadowed")\n'
            'raise RuntimeError("project json.py ran")\n')
        self.commit(self.project)
        result = self.install(cwd=self.project)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((self.project / "python-ran").exists())

    def test_git_environment_cannot_redirect_installer_to_another_repository(self):
        routing = {**self.env, "GIT_DIR": str(self.project / ".git"),
                   "GIT_WORK_TREE": str(self.project),
                   "GIT_INDEX_FILE": str(self.base / "wrong-index")}
        result = self.install(env=routing)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.project / ".kit-version").read_text(),
                         self.git(self.kit, "rev-parse", "HEAD") + "\n")
        self.commit(self.project)
        (self.kit / "skills/diagnose/SKILL.md").write_text("Dirty jig.\n")
        result = self.assert_refused_unchanged(env=routing)
        self.assertIn("jig's skills/", result.stderr)
        self.assertFalse((self.base / "wrong-index").exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
