#!/bin/sh
exec python3 -I - "$0" "$@" <<'PY'
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile


def refuse(reason):
    sys.exit("jig: " + reason)


def git_error(error):
    return error.stderr.decode().strip() or str(error)


def git(root, *args, raw=False):
    config = {"GIT_CONFIG_GLOBAL", "GIT_CONFIG_SYSTEM", "GIT_CONFIG_NOSYSTEM"}
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_") or k in config}
    env["GIT_OPTIONAL_LOCKS"] = "0"
    output = subprocess.check_output(["git", "--literal-pathspecs", "-C", str(root),
                                      *args], env=env, stderr=subprocess.PIPE)
    return output if raw else output.decode().rstrip("\n")


def remove(path):
    if path.is_symlink() or path.is_file():
        path.unlink()
    elif path.exists():
        shutil.rmtree(path)


def same(left, right):
    if left.is_symlink() or right.is_symlink():
        return left.is_symlink() and right.is_symlink() and os.readlink(left) == os.readlink(right)
    if left.is_dir() and right.is_dir():
        return (left.stat().st_mode == right.stat().st_mode
                and {p.name for p in left.iterdir()} == {p.name for p in right.iterdir()}
                and all(same(p, right / p.name) for p in left.iterdir()))
    return (left.is_file() and right.is_file() and left.stat().st_mode == right.stat().st_mode
            and left.read_bytes() == right.read_bytes())


def check_repository(target, repository):
    directory = target if target.is_dir() and not target.is_symlink() else target.parent
    while not directory.exists():
        directory = directory.parent
    if git(directory, "rev-parse", "--show-toplevel") != repository:
        refuse("managed path belongs to a different repository: " + str(target))
    if target.is_dir() and not target.is_symlink():
        for folder, directories, files in os.walk(target):
            if ".git" in directories or ".git" in files:
                refuse("nested repository in managed path: " + folder)


def install(project, source, commit, tags):
    header, body = (source / "agents/reviewer/AGENT.md").read_text().split("\n---\n", 1)
    fields = dict(line.split(": ", 1) for line in header.splitlines()[1:])
    # The source has only name and description; JSON strings are TOML basic strings.
    codex = "".join(key + " = " + json.dumps(value, ensure_ascii=False) + "\n"
                    for key, value in fields.items())
    instructions = body.replace("\\", "\\\\").replace('"', '\\"')
    codex += 'developer_instructions = """\n' + instructions + '"""\n'
    files = {".claude/agents/reviewer.md": header + "\n---\n" + body,
             ".codex/agents/reviewer.toml": codex,
             ".kit-version": commit + "\n" + (tags + "\n" if tags else "")}
    copies, links = {}, {}
    for skill in sorted((source / "skills").iterdir()):
        if skill.is_dir():
            copies[".agents/skills/" + skill.name] = skill
            links[".claude/skills/" + skill.name] = "../../.agents/skills/" + skill.name
    if not os.path.lexists(project / "loops"):
        copies["loops"] = source / "loops"
    paths = [*copies, *links, *files]
    repository = git(project, "rev-parse", "--show-toplevel")
    for name in paths:
        for parent in (project / name).parents:
            if parent == project:
                break
            if parent.is_symlink() or (parent.exists() and not parent.is_dir()):
                refuse("expected a real directory at " + str(parent))
        check_repository(project / name, repository)
    flagged = [entry for entry in git(project, "ls-files", "-v", "-z", "--", *paths).split("\0")
               if entry and (entry[0].islower() or entry[0] == "S")]
    if flagged:
        refuse("clear assume-unchanged/skip-worktree on managed paths first:\n" + "\n".join(flagged))
    changes = git(project, "status", "--porcelain", "--untracked-files=all", "--ignored", "--", *paths)
    if changes:
        refuse("commit or remove changes in the project's managed paths first:\n" + changes)
    # All refusal checks precede the first write. Existing loops/ belongs to the project.
    for name in paths:
        target = project / name
        if name in copies and same(copies[name], target):
            continue
        if name in links and target.is_symlink() and os.readlink(target) == links[name]:
            continue
        if name in files and not target.is_symlink() and target.is_file() and target.read_text() == files[name]:
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        if name in copies:
            with tempfile.TemporaryDirectory(prefix=".jig-" + target.name + "-", dir=target.parent) as folder:
                staged = Path(folder) / "copy"
                shutil.copytree(copies[name], staged, symlinks=True)
                remove(target)
                staged.rename(target)
        else:
            remove(target)
            if name in links:
                target.symlink_to(links[name])
            else:
                target.write_text(files[name])
    print("Installed jig " + commit + (" (" + ", ".join(tags.splitlines()) + ")" if tags else ""))


try:
    if len(sys.argv) != 3:
        refuse("usage: install.sh <project>")
    kit, project = Path(sys.argv[1]).resolve().parent, Path(sys.argv[2]).resolve()
    try:
        inside = git(project, "rev-parse", "--is-inside-work-tree")
    except subprocess.CalledProcessError as error:
        refuse("project must be a git work tree:\n" + git_error(error))
    if inside != "true":
        refuse("project must be a git work tree")
    changes = git(kit, "status", "--porcelain", "--untracked-files=all",
                  "--", "skills", "agents", "loops")
    if changes:
        refuse("commit or remove changes in jig's skills/, agents/ and loops/ first:\n" + changes)
    commit = git(kit, "rev-parse", "HEAD")
    tags = "\n".join(sorted(git(kit, "tag", "--points-at", commit).splitlines()))
    with tempfile.TemporaryDirectory(prefix="jig-source-") as folder:
        archive = git(kit, "archive", "--format=tar", commit, "skills", "agents", "loops", raw=True)
        with tarfile.open(fileobj=io.BytesIO(archive)) as tree:
            tree.extractall(folder)
        install(project, Path(folder), commit, tags)
except subprocess.CalledProcessError as error:
    refuse(git_error(error))
except (OSError, ValueError) as error:
    refuse(str(error))
PY
