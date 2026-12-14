#!/usr/bin/env python3
"""Exercise the public installer against disposable git repositories."""

import os
from pathlib import Path
import shutil
import stat
import subprocess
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
        self.tmp = tempfile.TemporaryDirectory(prefix="jig install ")
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.env = {key: value for key, value in os.environ.items()
                    if not key.startswith("GIT_")}
        self.env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
                        GIT_OPTIONAL_LOCKS="0")
        self.kit = self.repo("kit")
        for folder in ("skills", "agents", "loops"):
            shutil.copytree(ROOT / folder, self.kit / folder, symlinks=True)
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

    def install(self, project=None, *args):
        return subprocess.run(["sh", str(self.kit / "install.sh"),
                               str(project or self.project), *args],
                              cwd=self.base, env=self.env, text=True,
                              capture_output=True)

    def assert_refused_unchanged(self, project=None):
        project = project or self.project
        before = snapshot(project, timestamps=True)
        result = self.install(project)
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
                self.assert_refused_unchanged(project)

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

    def test_newer_tag_updates_copies_version_and_removes_stale_skill_files(self):
        self.assertEqual(self.install().returncode, 0)
        stale = self.project / ".agents/skills/diagnose/stale.md"
        stale.write_text("committed local addition\n")
        self.commit(self.project)
        (self.kit / "skills/diagnose/SKILL.md").write_text("New skill revision.\n")
        extra = self.kit / "skills/new-skill"
        extra.mkdir()
        (extra / "SKILL.md").write_text("A newly added folder.\n")
        self.commit(self.kit)
        self.git(self.kit, "tag", "v9.8.7")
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
                         self.git(self.kit, "rev-parse", "HEAD") + "\nv9.8.7\nv9.8.8\n")

    def test_symlinked_parent_refuses_without_touching_referent(self):
        outside = self.base / "outside"
        outside.mkdir()
        (outside / "keep").write_text("outside managed paths\n")
        (self.project / ".agents").symlink_to(outside, target_is_directory=True)
        self.commit(self.project)
        before = snapshot(outside, True)
        self.assert_refused_unchanged()
        self.assertEqual(snapshot(outside, True), before)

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
        self.assert_refused_unchanged(plain)
        bare = self.base / "bare"
        self.git(self.base, "init", "--bare", "-q", str(bare))
        self.assert_refused_unchanged(bare)

    def test_git_environment_cannot_redirect_installer_to_another_repository(self):
        self.env["GIT_DIR"] = str(self.project / ".git")
        self.env["GIT_WORK_TREE"] = str(self.project)
        self.env["GIT_INDEX_FILE"] = str(self.base / "wrong-index")
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((self.base / "wrong-index").exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
