#!/bin/sh
exec python3 - "$0" "$@" <<'PY'
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys


def refuse(reason):
    sys.exit("jig: " + reason)


def git(root, *args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env["GIT_OPTIONAL_LOCKS"] = "0"
    return subprocess.check_output(["git", "--literal-pathspecs", "-C", str(root),
                                    *args], env=env, stderr=subprocess.PIPE).decode().strip()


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


try:
    if len(sys.argv) != 3:
        refuse("usage: install.sh <project>")
    kit, project = Path(sys.argv[1]).resolve().parent, Path(sys.argv[2]).resolve()
    if git(project, "rev-parse", "--is-inside-work-tree") != "true":
        refuse("project must be a git work tree")
    if git(kit, "status", "--porcelain", "--untracked-files=all", "--ignored",
           "--", "skills", "agents", "loops"):
        refuse("commit or remove changes in jig's skills/, agents/ and loops/ first")
    commit = git(kit, "rev-parse", "HEAD")
    tags = git(kit, "tag", "--points-at", commit)
    header, body = (kit / "agents/reviewer/AGENT.md").read_text().split("\n---\n", 1)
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
    for skill in sorted((kit / "skills").iterdir()):
        if skill.is_dir():
            copies[".agents/skills/" + skill.name] = skill
            links[".claude/skills/" + skill.name] = "../../.agents/skills/" + skill.name
    if not os.path.lexists(project / "loops"):
        copies["loops"] = kit / "loops"
    paths = [*copies, *links, *files]
    for name in paths:
        for parent in (project / name).parents:
            if parent == project:
                break
            if parent.is_symlink() or (parent.exists() and not parent.is_dir()):
                refuse("expected a real directory at " + str(parent))
    if git(project, "status", "--porcelain", "--untracked-files=all", "--ignored", "--", *paths):
        refuse("commit or remove changes in the project's managed paths first")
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
        remove(target)
        if name in copies:
            shutil.copytree(copies[name], target, symlinks=True)
        elif name in links:
            target.symlink_to(links[name])
        else:
            target.write_text(files[name])
    print("Installed jig " + commit + (" (" + ", ".join(tags.splitlines()) + ")" if tags else ""))
except (OSError, subprocess.CalledProcessError, ValueError) as error:
    refuse(str(error))
PY
