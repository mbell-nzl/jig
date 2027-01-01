#!/usr/bin/env python3
import contextlib, hashlib, json, os, re, shlex, signal, sys, threading, time, uuid
from pathlib import Path
import subprocess as sp

HERE = Path(__file__).resolve().parent
CONTRACT = json.loads((HERE / "contract.json").read_text())
VERIFIED_EPICS = set()
ACTIVE, REPO = None, os.getenv("LOOP_GH_REPO", "")
OPERATIONS = dict(next="next.get", start="task.start", heartbeat="hold.heartbeat", park="hold.park", show="issue.show", status="project.status", backup="project.backup", done="task.done", check="check.execute", handoff="task.handoff", usage="usage.record")
def run(cwd, *args, allowed=(0,)):
    p = sp.run(args, cwd=cwd, capture_output=True, text=True)
    if p.returncode not in allowed: raise RuntimeError(f"{args}: exit {p.returncode}; stdout={p.stdout!r}; stderr={p.stderr!r}")
    return p.stdout.strip()
def required(value, path):
    if not path or value is None: return
    key, array, tail = path[0].removesuffix("[]"), path[0].endswith("[]"), path[1:]
    if key.endswith("?") and key[:-1] not in value: return
    child = value[key.removesuffix("?")]
    for item in child if array else [child]: required(item, tail)
def fid(cwd, *args):
    deadline, backoff = time.monotonic() + 180, 1
    while True:
        p = sp.run([os.getenv("LOOP_FID", "fid"), "--json", *args], cwd=cwd, capture_output=True, text=True)
        raw = p.stdout if p.returncode == 0 else p.stderr
        try:
            if not raw.strip(): raise ValueError("empty output")
            reply = json.loads(raw)
            expected = ".".join(args[:3]) if args[:2] == ("issue", "ac") else "epic.validation.verify" if args[0] == "epic" else args[0] + "." + args[1] if args[0] in ("review", "finding", "issue", "link") else "next.claim" if args[0] == "next" and "--claim" in args else OPERATIONS[args[0]]
            if reply["operation"] != expected: raise ValueError("unexpected operation")
            if p.returncode != 0 and reply["ok"] is False:
                error = reply["error"]
                if not isinstance(error, dict) or not isinstance(error.get("code"), str) or not isinstance(error.get("retryable"), bool):
                    raise ValueError("error must contain a string code and boolean retryable")
            if reply["contract_version"] == "fid-cli.v2" and p.returncode != 0 and reply["ok"] is False and reply["error"]["retryable"]:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    print("fid retry budget exhausted after 180 seconds", file=sys.stderr, flush=True)
                    raise ValueError("retry budget exhausted")
                delay = min(backoff, remaining)
                print(f"fid {args}: {reply['error']['code']}; retrying in {delay:g}s", file=sys.stderr, flush=True)
                time.sleep(delay)
                if time.monotonic() >= deadline:
                    print("fid retry budget exhausted after 180 seconds", file=sys.stderr, flush=True)
                    raise ValueError("retry budget exhausted")
                backoff = min(backoff * 2, 30)
                continue
            if reply["contract_version"] != "fid-cli.v2" or p.returncode != 0 or reply["ok"] is not True:
                raise ValueError(f"unsupported contract or command failure (exit {p.returncode})")
            result = reply["result"]
            if not isinstance(result, dict): raise ValueError("result must be an object")
            for path in CONTRACT["fields"][reply["operation"]]:
                required(result, path.split("."))
            if args[0] == "next" and (result["kind"] not in CONTRACT["next_kinds"] or result["waiting"] and result["waiting"]["kind"] not in CONTRACT["waiting_kinds"]):
                raise ValueError("unknown next.kind or waiting.kind")
            if args[0] == "next" and ((result["kind"] == "none") != (result["task"] is None) or "--claim" in args and (result["kind"] == "none") != (result["hold"] is None)): raise ValueError("missing task/hold or work on none")
            return result
        except (ValueError, KeyError, TypeError) as e:
            raise RuntimeError(f"fid {args}: {e}; reply={raw!r}; stdout={p.stdout!r}; stderr={p.stderr!r}") from e

def next_work(cwd, actor, model, claim=False):
    scope = ["--epic", os.environ["LOOP_EPIC"]] if os.getenv("LOOP_EPIC") else []
    return fid(cwd, "next", *scope, "--actor", actor, *(["--claim", "--model", model] if claim else []))
def task_stem(task):
    return Path(task["spec_md_path"]).stem if task["spec_md_path"] else task["id"]
def task_branch(task):
    stem = task_stem(task)
    title = task["title"].removeprefix(stem)
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    branch = stem + "-" + slug
    return branch if sp.run(["git", "check-ref-format", "--branch", branch], capture_output=True).returncode == 0 else task["id"] + "-" + slug
def pr_title(cwd, task):
    base = run(cwd, "git", "symbolic-ref", "refs/remotes/origin/HEAD")
    subjects = run(cwd, "git", "log", "--reverse", "--format=%s", base + "..HEAD").splitlines()
    if not subjects: raise RuntimeError("PR title requires a commit on the task branch")
    subject = next((s for s in subjects if re.match(r"^feat(?:\([^)]+\))?!?:", s)), subjects[0])
    return subject + " (" + task_stem(task) + ")"
def print_pending(cwd):
    status = fid(cwd, "status")
    for warning in status.get("warnings", []):
        if warning["kind"] == "review-post-pending":
            print(f"review-post-pending: {warning['summary']}; {warning['next_action']}", flush=True)
    return status
# str.isspace(), excluding LF and every other str.splitlines() separator.
# Used for headings, bullets, item indentation, trimming and comparison.
# Fence margins retain v0.1.0's separate 0–3 ASCII-space rule.
FORMATTING_WHITESPACE = "".join(c for c in map(chr, range(0x110000)) if c.isspace() and c.splitlines() == [c])
FORMATTING = "[" + re.escape(FORMATTING_WHITESPACE) + "]"

def leftover_bullet(line, first=False):
    return re.match(r"^(?:[-*+]|\d+[.)])" + FORMATTING + r"+(.+)$", line.lstrip(FORMATTING_WHITESPACE) if first else line)

def leftover_fits_fid(text):
    # fid CLI refusals: titles allow 512 UTF-8 bytes, criteria 4096;
    # both reject embedded ASCII controls. Check both before any write.
    return all(value and not value.isspace() and len(value.encode()) <= limit and not re.search(r"[\x00-\x1f\x7f]", value)
               for value, limit in ((text.split("\n")[0], 512), (" ".join(text.split("\n")), 4096)))
def report_lines(text):
    # Only LF ends a physical line. Keep CRLF and all other characters intact.
    lines = text.split("\n")
    return [line + "\n" for line in lines[:-1]] + ([lines[-1]] if lines[-1] else [])
def leftover_section(report):
    # Only top-level list items in a real level-two section are tasks. Fenced
    # examples elsewhere in a report cannot declare a section.
    lines, start, fence = report_lines(report), None, None
    # Remove just the physical ending for parsing; keep source bytes in lines.
    content = [line.removesuffix("\r\n").removesuffix("\n") for line in lines]
    spans, unfenced = [], set()
    active, first = False, True
    for i, line in enumerate(content):
        # Match v0.1.0's continuation rule: any indentation after a bullet
        # is detail. Fences there have no effect on section or bullet parsing.
        if not fence and start is not None and active and bool(line) and line[0] in FORMATTING_WHITESPACE:
            unfenced.add(i)
            continue
        marker = re.match(r"^ {0,3}(`{3,}|~{3,})", line)
        if fence:
            if re.fullmatch(r" {0,3}" + re.escape(fence[0]) + "{" + str(len(fence)) + ",}" + FORMATTING + "*", line): fence = None
            continue
        if marker:
            fence = marker[1]
            active = False
            first = False
            continue
        unfenced.add(i)
        heading = re.match(r"^(#{1,2})" + FORMATTING + r"+(.+)$", line)
        if not heading:
            if start is not None and line.strip(FORMATTING_WHITESPACE):
                bullet = leftover_bullet(line, first)
                active = bool(bullet and bullet[1].strip(FORMATTING_WHITESPACE))
                first = False
            continue
        if start is not None:
            spans.append((start, i))
            start = None
        # Trim the suffix separately; overlapping regex repetitions backtrack
        # on long internal whitespace. Keep v0.1.0's closing-hash rule.
        heading_text = heading[2].rstrip(FORMATTING_WHITESPACE).rstrip("#").strip(FORMATTING_WHITESPACE)
        if heading[1] == "##" and heading_text.lower() == "left over":
            start = i + 1
        active, first = False, True
    if start is not None: spans.append((start, len(lines)))
    sections, items, kept_count = [], [], 0
    for start, end in spans:
        candidates, kept, blanks, active = [], [], [], False
        first = next((i for i in range(start, end) if content[i].strip(FORMATTING_WHITESPACE)), end)
        for i in range(start, end):
            line = content[i]
            # v0.1.0 stripped the whole section before parsing, so its first
            # bullet could be indented. Keep that normalisation and its keys.
            bullet = leftover_bullet(line, i == first) if i in unfenced else None
            if i not in unfenced:
                kept.extend([*blanks, i])
                blanks = []
                active = False
            elif bullet and bullet[1].strip(FORMATTING_WHITESPACE):
                kept.extend(blanks)
                blanks = []
                candidates.append([bullet[1].strip(FORMATTING_WHITESPACE), [i]])
                active = True
            elif not line.strip(FORMATTING_WHITESPACE): blanks.append(i)
            elif active and bool(line) and line[0] in FORMATTING_WHITESPACE:
                candidates[-1][0] += "\n" * len(blanks) + "\n" + line.strip(FORMATTING_WHITESPACE)
                candidates[-1][1].extend([*blanks, i])
                blanks = []
            else:
                kept.extend(blanks)
                blanks = []
                kept.append(i)
                active = False
        kept.extend(blanks)
        section_items, rejected = [], set()
        for text, indices in candidates:
            text = text.strip(FORMATTING_WHITESPACE + "\n")
            if leftover_fits_fid(text): section_items.append(text)
            else:
                kept.extend(indices)
                rejected.update(indices)
        section_items = list(dict.fromkeys(section_items))
        kept.sort()
        if section_items:
            kept = [i for i in kept if i not in unfenced or i in rejected or content[i].strip(FORMATTING_WHITESPACE).lower() not in ("none", "none.")]
        # A lone None is the usual empty marker, not prose worth logging.
        kept_count += sum(bool(content[i].strip(FORMATTING_WHITESPACE)) and (i not in unfenced or i in rejected or content[i].strip(FORMATTING_WHITESPACE).lower() not in ("none", "none.")) for i in kept)
        sections.append((start, end, section_items, [lines[i] for i in kept]))
        items.extend(section_items)
    return sections, list(dict.fromkeys(items)), kept_count
def file_leftovers(cwd, actor, task_id, report_path):
    with report_path.open(newline="") as stream: report = stream.read()
    sections, items, kept_count = leftover_section(report)
    if kept_count:
        print(f"left over: kept {kept_count} line{'s' if kept_count != 1 else ''} in the PR body ({task_id})", flush=True)
    if not items: return report_path
    epic = os.getenv("LOOP_BACKLOG_EPIC", "")
    if not epic.strip(): raise RuntimeError("LOOP_BACKLOG_EPIC must name the backlog epic for Left over tasks")
    if not actor.startswith("agent:"): raise RuntimeError("Left over tasks require an agent builder actor so they await acceptance")
    rendered = {}
    for text in items:
        # The journal owns retry state. Keys survive new sessions, report paths,
        # item reordering and changed heads; partial filing resumes each step.
        key = "loop-leftover-" + hashlib.sha256(json.dumps([task_id, text]).encode()).hexdigest()
        discovered = fid(cwd, "issue", "create", "--kind", "task", "--lane", "standard", "--title", text.split("\n")[0],
                         "--epic", epic, "--actor", actor, "--idempotency-key", key + "-create")["issue"]["id"]
        fid(cwd, "issue", "ac", "add", discovered, "--ordinal", "1", "--text", " ".join(text.split("\n")), "--actor", actor, "--idempotency-key", key + "-criterion")
        fid(cwd, "link", "add", discovered, "discovered_from", task_id, "--from-type", "issue", "--to-type", "issue",
            "--actor", actor, "--idempotency-key", key + "-link")
        rendered[text] = f"- `{discovered}`: " + text.replace("\n", "\n  ")
        print(f"left over: {discovered} discovered_from {task_id}", flush=True)
    lines, chunks, cursor = report_lines(report), [], 0
    for start, end, section_items, kept in sections:
        if not section_items: continue  # Leave empty sections exactly as written.
        chunks.append("".join(lines[cursor:start]))
        chunks.append("\n" + "\n".join(rendered[text] for text in section_items) + "\n\n" + "".join(kept))
        cursor = end
    chunks.append("".join(lines[cursor:]))
    body = report_path.with_name("pr-body.md")
    body.write_text("".join(chunks))
    return body
def record_answers(cwd, actor, task_id, path):
    try:
        entries = json.loads(path.read_text())
        if not isinstance(entries, list): raise ValueError("expected a JSON list")
        findings = {f["id"]: f for r in fid(cwd, "review", "list", task_id)["rounds"] for f in r["findings"]}
        seen, pending = set(), []
        # Validate the entire file before recording any entry.
        for entry in entries:
            if not isinstance(entry, dict) or set(entry) not in ({"finding_id", "answer"}, {"finding_id", "defer"}):
                raise ValueError("each entry needs finding_id and exactly one of answer or defer")
            verb = "answer" if "answer" in entry else "defer"
            finding_id, text = entry["finding_id"], entry[verb]
            if not isinstance(finding_id, str) or finding_id not in findings or finding_id in seen:
                raise ValueError(f"unknown or repeated finding_id: {finding_id!r}")
            if not isinstance(text, str) or not text.strip(): raise ValueError(f"blank or invalid {verb} for {finding_id}")
            seen.add(finding_id)
            finding = findings[finding_id]
            if any(r["actor"] == actor for r in finding.get("responses", [])): continue
            if not finding["open"]: raise ValueError(f"finding is closed: {finding_id}")
            if verb == "defer" and finding["severity"] not in ("minor", "nit"):
                raise ValueError(f"only a minor or nit can be deferred: {finding_id}")
            pending.append((verb, finding_id, text))
    except (OSError, ValueError) as error:
        raise RuntimeError(f"invalid answers file {path}: {error}") from error
    for verb, finding_id, text in pending:
        response = fid(cwd, "finding", verb, finding_id, "--actor", actor, "--text" if verb == "answer" else "--title", text)
        print("finding:", json.dumps(response), flush=True)
    print_pending(cwd)
def record_review(cwd, actor, model, task_id, path, stream, key):
    def unique_fields(pairs):
        fields = {}
        for name, value in pairs:
            if name in fields:
                raise ValueError(f"duplicate review JSON key: {name!r}")
            fields[name] = value
        return fields
    review_input = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_fields)
    if review_input.get("stream") != stream:
        raise RuntimeError("review output stream differs from requested work")
    reviewer = review_input.get("reviewer")
    if not isinstance(reviewer, dict):
        reviewer = {}
    replacements = []
    for field, selected in (("actor", actor), ("model", model)):
        if reviewer.get(field) != selected:
            replacements.append(f"reviewer.{field} {reviewer.get(field)!r} -> {selected!r}")
        reviewer[field] = selected
    review_input["reviewer"] = reviewer
    if replacements:
        print("review attribution replaced: " + "; ".join(replacements), flush=True)
    if review_input.get("dispositions"):
        closed = {f["id"] for r in fid(cwd, "review", "list", task_id)["rounds"] for f in r["findings"] if not f["open"]}
        pending = []
        for disposition in review_input["dispositions"]:
            if disposition["finding_id"] in closed:
                print(f"dropped disposition of closed finding: {disposition['finding_id']}", flush=True)
            else:
                pending.append(disposition)
        if len(pending) != len(review_input["dispositions"]):
            review_input["dispositions"] = pending
    input_path = path.with_name("review-input.json")
    input_path.unlink(missing_ok=True)
    with input_path.open("x", encoding="utf-8") as prepared:
        prepared.write(json.dumps(review_input, ensure_ascii=False, separators=(",", ":")))
    return fid(cwd, "review", "record", task_id, "--input", str(input_path), "--actor", actor, "--idempotency-key", key)
def verify_epics(cwd, actor, status):
    for item in status["needs_you"]:
        if item["kind"] != "epic-validation-verify": continue
        epic = item["subject"]["id"]
        if os.getenv("LOOP_EPIC") and epic != os.environ["LOOP_EPIC"]: continue
        if epic in VERIFIED_EPICS: continue
        VERIFIED_EPICS.add(epic)
        result = fid(cwd, "epic", "validation", "verify", epic, "--actor", actor, "--idempotency-key", "loop-validation-" + uuid.uuid4().hex)
        print("epic validation:", json.dumps(result), flush=True)

def done(cwd, actor):
    for outcome in fid(cwd, "done", "--actor", actor)["outcomes"]:
        if outcome["status"] not in ("completed", "waiting", "refused", "github-unavailable"): raise RuntimeError(f"unknown done outcome: {outcome!r}")
        print("done:", json.dumps(outcome), flush=True)
    status = print_pending(cwd)
    verify_epics(cwd, actor, status)
    for item in status["needs_you"]:
        if item["kind"] in ("merge", "approval"):
            shown = fid(cwd, "show", item["subject"]["id"])
            if os.getenv("LOOP_EPIC") and shown["issue"]["parent_id"] != os.environ["LOOP_EPIC"]: continue
            pr = shown["handoff"]["pr"]
            if json.loads(run(cwd, "gh", "pr", "view", pr, "--repo", REPO, "--json", "isDraft"))["isDraft"]:
                run(cwd, "gh", "pr", "ready", pr, "--repo", REPO)
def agent_settings(role):
    prefix = "LOOP_" + role.upper()
    fallback = "LOOP_REVIEWER" if role == "separate_reviewer" else prefix
    command = shlex.split(os.getenv(prefix + "_COMMAND", os.getenv(fallback + "_COMMAND", "codex exec --json -m {model} --add-dir {git_dir} --add-dir {common_dir} --add-dir {output_dir} -")))
    if not command or not command[0].strip():
        raise ValueError(f"{prefix}_COMMAND must name an executable")
    usage_format = os.getenv(prefix + "_USAGE", os.getenv(fallback + "_USAGE", "codex"))
    if usage_format not in ("codex", "claude", "none"):
        raise ValueError(f"invalid {role} usage format: {usage_format}")
    if usage_format == "codex" and "--json" not in command[1:]:
        raise ValueError(f"{prefix}_COMMAND must include --json when {prefix}_USAGE=codex")
    return command, usage_format

def agent(cwd, role, actor, model, work, output):
    # Agent sessions need their selected work, without the project's queue.
    work = work.copy()
    work.pop("queue", None)
    settings_role = "separate_reviewer" if role == "reviewer" and work["review"]["stream"] == "separate" else role
    command, usage_format = agent_settings(settings_role)
    hold, session = work["hold"]["id"], output.name
    shown = fid(cwd, "show", work["task"]["id"])
    context = {"work": work, "task": shown["issue"], "reviews": fid(cwd, "review", "list", work["task"]["id"])}
    if role == "judge":
        context["receipts"] = shown
        context["pr"] = json.loads(run(cwd, "gh", "pr", "view", work["review"]["handoff"]["pr"], "--repo", REPO,
                                       "--json", "url,title,body,comments,reviews,headRefName,headRefOid,baseRefName,baseRefOid"))
    if work.get("review", {}).get("stream") == "separate":
        rounds = [r for r in context["reviews"]["rounds"] if r["stream"] == "separate"]
        own_rounds = {r["id"] for r in rounds}
        # Decision 18: a later round must still be able to resolve any open major.
        findings = [f for f in work["review"].get("findings", [])
                    if f["id"].rsplit("-", 1)[0] in own_rounds or f["open"] and f["severity"] == "major"]
        context["work"] = {**work, "review": {**work["review"], "findings": findings}}
        context["reviews"]["rounds"] = rounds
    (output / "context.json").write_text(json.dumps(context))
    spec = context["task"]["spec_md_path"]
    prompt = (HERE / "prompts" / (role + ".md")).read_text() + "\n" + json.dumps(context) + "\n" + ((Path(cwd) / spec).read_text() if spec else "")
    (output / "prompt.md").write_text(prompt)
    env = {**os.environ, **{"LOOP_" + k: str(v) for k, v in {"FID": os.getenv("LOOP_FID", "fid"), "ACTOR": actor, "MODEL": model, "HOLD": hold, "SESSION": session, "CONTEXT": output / "context.json", "REPORT": output / "report.md", "REVIEW": output / "review.json", "ANSWERS": output / "answers.json"}.items()}}
    interval = fid(cwd, "heartbeat", "--hold", hold, "--actor", actor)["heartbeat_interval_seconds"]
    stop, errors = threading.Event(), []
    def renew():
        while not stop.wait(interval) and not errors:
            try:
                fid(cwd, "heartbeat", "--hold", hold, "--actor", actor)
            except Exception as e:
                errors.append(e)
    thread = threading.Thread(target=renew, daemon=True)
    command = [s.format(model=model.split("/", 1)[1], git_dir=run(cwd, "git", "rev-parse", "--absolute-git-dir"), common_dir=run(cwd, "git", "rev-parse", "--path-format=absolute", "--git-common-dir"), output_dir=str(output)) for s in command]
    version = ""
    try:
        probe = sp.run([command[0], "--version"], cwd=cwd, env=env, capture_output=True, text=True, timeout=5)
        if probe.returncode == 0:
            version = probe.stdout.strip()
    except (OSError, sp.TimeoutExpired):
        pass
    try:
        with (output / "prompt.md").open() as inp, (output / "agent.stdout").open("w") as stdout, (output / "agent.stderr").open("w") as stderr:
            child = sp.Popen(command, cwd=cwd, env=env, stdin=inp, stdout=stdout, stderr=stderr, start_new_session=True)
            thread.start()
            try:
                while child.poll() is None and not errors:
                    stop.wait(0.05)
                if errors or child.returncode != 0:
                    raise RuntimeError(f"agent failed: {errors or child.returncode}; see {output / 'agent.stderr'}")
            finally:
                stop.set()
                with contextlib.suppress(ProcessLookupError):
                    os.killpg(child.pid, signal.SIGKILL)
                child.wait()
                thread.join()
            if errors:
                raise RuntimeError(f"agent failed: {errors}; see {output / 'agent.stderr'}")
    finally:
        if usage_format != "none":
            try:
                version_flag = ["--tool-version", version] if version else []
                recorded = fid(cwd, "usage", "record", "--hold", hold, "--actor", actor,
                               "--tool", usage_format, "--tool-output", str(output / "agent.stdout"),
                               *version_flag, "--idempotency-key", session + "-usage")
                print("usage:", json.dumps(recorded), flush=True)
            except Exception as error:
                print(f"usage record failed: {error}", file=sys.stderr, flush=True)
    return context

def main():
    global ACTIVE
    for role in ("builder", "reviewer", "judge", "separate_reviewer"): agent_settings(role)
    if not REPO.strip(): raise ValueError("LOOP_GH_REPO must name the project's owner/repository; set it before starting the loop")
    build = run(Path.cwd(), "git", "rev-parse", "--show-toplevel")
    actors = [os.getenv("LOOP_" + r + "_ACTOR", "agent:sol-" + r.lower()) for r in ("BUILDER", "REVIEWER", "JUDGE")]
    models = [os.getenv("LOOP_" + r + "_MODEL", "openai/gpt-6.1-sol") for r in ("BUILDER", "REVIEWER", "JUDGE")]
    separate_actor = os.getenv("LOOP_SEPARATE_REVIEWER_ACTOR", actors[1])
    separate_model = os.getenv("LOOP_SEPARATE_REVIEWER_MODEL", models[1])
    if len(set(actors)) != 3: raise ValueError("builder, reviewer and judge actors must differ")
    if separate_actor in (actors[0], actors[2]): raise ValueError("separate reviewer actor must differ from builder and judge actors")
    next_work(build, actors[0], models[0])
    done(build, actors[0])
    review = os.getenv("LOOP_REVIEW_WORKTREE", build + "-review")
    if not Path(review).exists(): run(build, "git", "worktree", "add", "--detach", review, "HEAD")
    while True:
        peek = next_work(review, actors[1], models[1])
        if peek["kind"] == "none" and (peek.get("waiting") or {}).get("kind") == "review" and separate_actor != actors[1]:
            # A live hold here is only served to its actor after a restart.
            separate_peek = next_work(review, separate_actor, separate_model)
            if separate_peek["kind"] == "review" and separate_peek["review"]["stream"] == "separate": peek = separate_peek
        if peek["kind"] != "review":
            judge_peek = next_work(review, actors[2], models[2])
            if judge_peek["kind"] == "judge": peek = judge_peek
        is_review = peek["kind"] in ("review", "judge")
        role_index = 2 if peek["kind"] == "judge" else 1 if is_review else 0
        role = ("builder", "reviewer", "judge")[role_index]
        cwd, actor, model = review if is_review else build, actors[role_index], models[role_index]
        if role == "reviewer" and peek["review"]["stream"] == "separate": actor, model = separate_actor, separate_model
        work = next_work(cwd, actor, model, True)
        if work["kind"] == "none":
            print("none:", json.dumps(work["waiting"]), flush=True)
            done(build, actors[0])
            return
        if (work["kind"] in ("review", "judge")) != is_review or is_review and work["kind"] != peek["kind"]:
            raise RuntimeError(f"work selection changed roles: {work!r}")
        if is_review and (work["task"]["id"], work["review"]["handoff"]["id"], work["review"]["stream"]) != (peek["task"]["id"], peek["review"]["handoff"]["id"], peek["review"]["stream"]):
            raise RuntimeError(f"work selection changed task, hand-off or stream: peek={peek!r}; claim={work!r}")
        if is_review and "model" in work["hold"] and work["hold"]["model"] != model:
            model_setting = "LOOP_" + ("SEPARATE_REVIEWER" if role == "reviewer" and work["review"]["stream"] == "separate" else role.upper()) + "_MODEL"
            raise RuntimeError(f"review hold {work['hold']['id']} uses model {work['hold']['model']!r}, but {model_setting} selects {model!r}; restart with {model_setting}={work['hold']['model']!r} or let the hold lapse before retrying with the selected model")
        hold = ["--hold", work["hold"]["id"], "--actor", actor]
        ACTIVE = (cwd, hold, is_review)
        output = Path(run(build, "git", "rev-parse", "--absolute-git-dir")) / "fid-loop/runs" / uuid.uuid4().hex
        output.mkdir(parents=True)
        print(f"{work['kind']}: {work['task']['id']} ({output})", flush=True)
        if is_review:
            if run(cwd, "git", "status", "--porcelain"): raise RuntimeError("review worktree has uncommitted changes")
            run(cwd, "git", "checkout", "--detach", work["review"]["handoff"]["head"])
        else:
            fid(cwd, "start", *hold, "--idempotency-key", output.name + "-start")
            if work["kind"] == "new":
                if run(cwd, "git", "status", "--porcelain"): raise RuntimeError("new work needs a clean worktree")
                task = fid(cwd, "show", work["task"]["id"])["issue"]
                run(cwd, "git", "switch", "-c", task_branch(task), run(cwd, "git", "symbolic-ref", "refs/remotes/origin/HEAD"))
            branch = run(cwd, "git", "branch", "--show-current")
            if branch in ("", "main", run(cwd, "git", "symbolic-ref", "--short", "refs/remotes/origin/HEAD").removeprefix("origin/")): raise RuntimeError("build requires a task branch")
            if work.get("rework", {}).get("cause") == "default-conflict":
                run(cwd, "git", "merge", "--no-edit", work["rework"]["default_ref"], allowed=(0, 1))
        context = agent(cwd, role, actor, model, work, output)
        if is_review:
            if run(cwd, "git", "rev-parse", "HEAD") != work["review"]["handoff"]["head"] or run(cwd, "git", "status", "--porcelain"):
                raise RuntimeError("review agent changed the head or left uncommitted changes")
            record_review(cwd, actor, model, work["task"]["id"], output / "review.json", work["review"]["stream"], output.name)
        elif next_work(cwd, actor, model)["kind"] != "none":
            if run(cwd, "git", "status", "--porcelain"): raise RuntimeError(f"agent left uncommitted changes; see {output}")
            if work["kind"] == "rework" or any(f["open"] for r in context["reviews"]["rounds"] for f in r["findings"]):
                record_answers(cwd, actor, work["task"]["id"], output / "answers.json")
            checks = fid(cwd, "show", work["task"]["id"])["checks"]
            if all(c["satisfied"] is True for c in checks if c["required"] is True):
                print(f"reusing required checks for {work['task']['id']} on the current tree", flush=True)
            else:
                fid(cwd, "check", *hold, "--idempotency-key", output.name + "-check")
            if run(cwd, "git", "branch", "--show-current") != branch: raise RuntimeError("agent changed the task branch")
            body = file_leftovers(cwd, actor, work["task"]["id"], output / "report.md")
            run(cwd, "git", "push", "-u", "origin", branch)
            prs = json.loads(run(cwd, "gh", "pr", "list", "--repo", REPO, "--head", branch, "--state", "open", "--json", "url"))
            pr = prs[0]["url"] if prs else run(cwd, "gh", "pr", "create", "--repo", REPO, "--draft", "--head", branch, "--title", pr_title(cwd, context["task"]), "--body-file", str(body))
            if prs: run(cwd, "gh", "pr", "edit", pr, "--repo", REPO, "--body-file", str(body))
            fid(cwd, "handoff", *hold, "--pr", pr, "--idempotency-key", output.name + "-handoff")
        ACTIVE = None
        print("backup:", json.dumps(fid(cwd, "backup")), flush=True)

if __name__ == "__main__":
    try: main()
    except (Exception, KeyboardInterrupt) as error:
        print(f"loop stopped: {str(error) or 'Ctrl-C'}", file=sys.stderr)
        if ACTIVE:
            cwd, hold, reviewing = ACTIVE
            for args in ([] if reviewing else [("park", *hold, "--interrupted", "--reason", str(error)[:500] or "Ctrl-C", "--idempotency-key", uuid.uuid4().hex)]) + [("backup",)]:
                try: fid(cwd, *args)
                except Exception as park_error: print(f"park/backup failed: {park_error}", file=sys.stderr)
        sys.exit(1)
