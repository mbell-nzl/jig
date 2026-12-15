#!/bin/sh
# Guard against uncommitted work at managed paths, wrong directories and stale or
# edited jig checkouts, not adversarial repositories or concurrent writers.
exec python3 -I - "$0" "$@" <<'PY'
import io
from contextlib import ExitStack
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def refuse(reason):
    sys.exit("jig: " + reason)


def git_error(error):
    return error.stderr.decode().strip() or str(error)


def git(root, *args, raw=False, input=None):
    config = {"GIT_CONFIG_GLOBAL", "GIT_CONFIG_SYSTEM", "GIT_CONFIG_NOSYSTEM"}
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_") or k in config}
    env["GIT_OPTIONAL_LOCKS"] = "0"
    env["GIT_NO_REPLACE_OBJECTS"] = "1"
    result = subprocess.run(["git", "--literal-pathspecs", "-C", str(root), *args],
                            env=env, input=input, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, check=True)
    if args[0] == "status" and result.stderr:
        refuse("git status reported a warning:\n" + os.fsdecode(result.stderr).strip())
    output = result.stdout
    return output if raw else output.decode().rstrip("\n")


def read_commit(kit, commit, source):
    entries, skills = [], []
    for entry in git(kit, "ls-tree", "-r", "-t", "-z", commit, "--",
                     "skills", "agents", "loops", raw=True).split(b"\0"):
        if not entry:
            continue
        metadata, name = entry.split(b"\t", 1)
        mode, kind, oid = metadata.split()
        target = source / os.fsdecode(name)
        if mode == b"040000" and kind == b"tree":
            target.mkdir(parents=True, exist_ok=True)
            if name.startswith(b"skills/") and name.count(b"/") == 1:
                skills.append(target)
            continue
        if mode not in (b"100644", b"100755", b"120000") or kind != b"blob":
            refuse("unsupported source mode " + mode.decode() + ": " + os.fsdecode(name))
        entries.append((mode, oid, target))
    blobs = io.BytesIO(git(kit, "cat-file", "--batch", raw=True,
                           input=b"".join(oid + b"\n" for _, oid, _ in entries)))
    for mode, oid, target in entries:
        blob_oid, kind, size = blobs.readline().split()
        data = blobs.read(int(size))
        if blob_oid != oid or kind != b"blob" or blobs.read(1) != b"\n":
            refuse("invalid git blob response for " + str(target))
        target.parent.mkdir(parents=True, exist_ok=True)
        if mode == b"120000":
            target.symlink_to(os.fsdecode(data))
        else:
            target.write_bytes(data)
            target.chmod(0o755 if mode == b"100755" else 0o644)
    return skills


def same(left, right):
    if left.is_symlink() or right.is_symlink():
        return left.is_symlink() and right.is_symlink() and os.readlink(left) == os.readlink(right)
    if left.is_dir() and right.is_dir():
        return (left.stat().st_mode == right.stat().st_mode
                and {p.name for p in left.iterdir()} == {p.name for p in right.iterdir()}
                and all(same(p, right / p.name) for p in left.iterdir()))
    return (left.is_file() and right.is_file() and left.stat().st_mode == right.stat().st_mode
            and left.read_bytes() == right.read_bytes())


def walk_error(error):
    raise error


def check_repository(target, repository):
    directory = target if target.is_dir() and not target.is_symlink() else target.parent
    while not directory.exists():
        directory = directory.parent
    if git(directory, "rev-parse", "--show-toplevel") != repository:
        refuse("managed path belongs to a different repository: " + str(target))
    if target.is_dir() and not target.is_symlink():
        for folder, directories, files in os.walk(target, onerror=walk_error):
            if ".git" in directories or ".git" in files:
                refuse("nested repository in managed path: " + folder)


def publish(project, copies, links, files):
    # Prepare managed leaves on their target filesystem; parents stay project owned.
    with ExitStack() as cleanup:
        areas, units = {}, {}
        for name in [*copies, *links, *files]:
            target = project / name
            if name in copies and same(copies[name], target):
                continue
            if name in links and target.is_symlink() and os.readlink(target) == links[name]:
                continue
            if (name in files and not target.is_symlink() and target.is_file()
                    and target.read_bytes() == files[name]):
                continue
            parent = target.parent
            while not parent.exists():
                parent = parent.parent
            device = parent.stat().st_dev
            if device not in areas:
                parent = project if project.stat().st_dev == device else parent
                areas[device] = Path(cleanup.enter_context(
                    tempfile.TemporaryDirectory(prefix=".jig-", dir=parent)))
            area = areas[device]
            staged = area / "new" / target.relative_to(project)
            staged.parent.mkdir(parents=True, exist_ok=True)
            if name in copies:
                shutil.copytree(copies[name], staged, symlinks=True)
            elif name in links:
                staged.symlink_to(links[name])
            else:
                staged.write_bytes(files[name])
                staged.chmod(0o644)
            units[target] = area
        for unit, area in units.items():
            (area / "old" / unit.relative_to(project)).parent.mkdir(parents=True, exist_ok=True)
        # Every copy, render and comparison has succeeded before the first rename.
        for unit, area in units.items():
            staged = area / "new" / unit.relative_to(project)
            unit.parent.mkdir(parents=True, exist_ok=True)
            if unit == project / "loops":
                if not os.path.lexists(unit):
                    staged.rename(unit)
                continue
            backup = area / "old" / unit.relative_to(project)
            existed = os.path.lexists(unit)
            if existed:
                unit.rename(backup)
            try:
                staged.rename(unit)
            except OSError:
                if existed:
                    backup.rename(unit)
                raise


def install(project, source, commit, tags, skills):
    reviewer = source / "agents/reviewer/AGENT.md"
    if any(path.is_symlink() for path in (source / "agents", reviewer.parent, reviewer)):
        refuse("reviewer source must be a real file in the commit")
    header, body = reviewer.read_text().split("\n---\n", 1)
    fields = dict(line.split(": ", 1) for line in header.splitlines()[1:])
    # The source has only name and description; JSON strings are TOML basic strings.
    codex = "".join(key + " = " + json.dumps(value, ensure_ascii=False) + "\n"
                    for key, value in fields.items())
    instructions = body.replace("\\", "\\\\").replace('"', '\\"')
    codex += 'developer_instructions = """\n' + instructions + '"""\n'
    files = {".claude/agents/reviewer.md": header + "\n---\n" + body,
             ".codex/agents/reviewer.toml": codex,
             ".kit-version": commit + "\n" + (tags + "\n" if tags else "")}
    files = {name: content.encode("utf-8") for name, content in files.items()}
    copies, links = {}, {}
    for skill in sorted(skills):
        copies[".agents/skills/" + skill.name] = skill
        links[".claude/skills/" + skill.name] = "../../.agents/skills/" + skill.name
    if not os.path.lexists(project / "loops"):
        if (source / "loops").is_symlink():
            refuse("loop source must be a real directory in the commit")
        copies["loops"] = source / "loops"
    paths = [*copies, *links, *files]
    repository = git(project, "rev-parse", "--show-toplevel")
    for entry in git(project, "ls-files", "-s", "-z", raw=True).split(b"\0"):
        if not entry:
            continue
        metadata, name = entry.split(b"\t", 1)
        name = os.fsdecode(name)
        if metadata.split()[0] == b"160000":
            link = Path(name)
            if any(link == Path(path) or link in Path(path).parents or Path(path) in link.parents
                   for path in paths):
                refuse("repository gitlink overlaps managed path: " + name)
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
    publish(project, copies, links, files)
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
    if Path(git(project, "rev-parse", "--show-toplevel")).resolve() != project:
        refuse("project must be the git work tree root")
    changes = git(kit, "status", "--porcelain", "--untracked-files=all",
                  "--", "skills", "agents", "loops")
    if changes:
        refuse("commit or remove changes in jig's skills/, agents/ and loops/ first:\n" + changes)
    commit = git(kit, "rev-parse", "HEAD")
    tags = "\n".join(sorted(git(kit, "tag", "--points-at", commit).splitlines()))
    os.umask(0o022)
    with tempfile.TemporaryDirectory(prefix="jig-source-") as folder:
        skills = read_commit(kit, commit, Path(folder))
        install(project, Path(folder), commit, tags, skills)
except subprocess.CalledProcessError as error:
    refuse(git_error(error))
except (OSError, ValueError) as error:
    refuse(str(error))
PY
