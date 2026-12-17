"""Builder report filing, including partial writes and repeated hand-offs."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest import mock

import loop


class LeftoversTest(unittest.TestCase):
    def test_report_items(self):
        for section, expected in (
            ("", []), ("## Left over\nNone.\n", []),
            ("## Left over\n- First task\n  Keep `details` intact.\n\n- Second task\n", ["First task\nKeep `details` intact.", "Second task"]),
            ("## Left over\n1. First task\n2. Second task\n", ["First task", "Second task"]),
            ("```md\n## Left over\n- Example only\n```\n", []),
            ("~~~md\n## Left over\n- Example only\n~~~\n## Left over\n- Real task\n", ["Real task"]),
            ("## Left over ##\n- Same task\n- Same task\n", ["Same task"]),
        ):
            with self.subTest(section=section):
                report = "Report\n\n" + section + "\n## Rollback\nRevert.\n"
                self.assertEqual(loop.leftover_section(report)[1], expected)

    def test_report_prose_is_kept_while_bullets_are_filed(self):
        cases = (
            ("## Left over\nNone.\nFinal git status --short: exit 0, clean tree.\n", [], None, 1),
            ("## Left over\nUnexpected prose\n", [], None, 1),
            ("## Left over\n- \n", [], None, 1),
            ("## Left over\nNone.\n- Task\n", ["Task"],
             "## Left over\n\n- `FID-1`: Task\n\n", 0),
            ("## Left over\nNone.\n- None.\n", ["None."],
             "## Left over\n\n- `FID-1`: None.\n\n", 0),
            ("## Left over\nBefore.\n- First\nBetween.\n- Second\nAfter.\n", ["First", "Second"],
             "## Left over\n\n- `FID-1`: First\n- `FID-2`: Second\n\nBefore.\nBetween.\nAfter.\n", 3),
            ("## Left over\n- \nNone\n+ First\n* Second\n3) Third\n- First\n", ["First", "Second", "Third"],
             "## Left over\n\n- `FID-1`: First\n- `FID-2`: Second\n- `FID-3`: Third\n\n- \n", 1),
            ("## Left over\n- First\nFirst note.\n## Results\nChecked.\n## Left over ##\nSecond note.\n- Second\n- First\n", ["First", "Second"],
             "## Left over\n\n- `FID-1`: First\n\nFirst note.\n## Results\nChecked.\n## Left over ##\n\n- `FID-2`: Second\n- `FID-1`: First\n\nSecond note.\n", 2),
            ("## Left over\nNone.\nKeep this section.\n## Left over\n- Task\n", ["Task"],
             "## Left over\nNone.\nKeep this section.\n## Left over\n\n- `FID-1`: Task\n\n", 1),
            ("## Left over\n- Task\nProse.\n  More prose.\n- \nNone.\nTail without newline", ["Task"],
             "## Left over\n\n- `FID-1`: Task\n\nProse.\n  More prose.\n- \nTail without newline", 4),
            ("## Left over\n```md\n## Left over\n- Example only\n```\n- Task\n", ["Task"],
             "## Left over\n\n- `FID-1`: Task\n\n```md\n## Left over\n- Example only\n```\n", 4),
            ("## Left over\r\n- Task\r\nKeep these bytes.  \r\n", ["Task"],
             "## Left over\r\n\n- `FID-1`: Task\n\nKeep these bytes.  \r\n", 1),
        )
        for text, titles, expected, kept in cases:
            with self.subTest(report=text), tempfile.TemporaryDirectory() as tmp:
                report = Path(tmp) / "report.md"
                report.write_text(text)
                def fid_reply(cwd, *args):
                    if args[:2] == ("issue", "create"):
                        title = args[args.index("--title") + 1]
                        return {"issue": {"id": "FID-" + str(titles.index(title) + 1)}}
                    return {}
                with mock.patch.dict(os.environ, {"LOOP_BACKLOG_EPIC": "FID-backlog" if titles else ""}), \
                     mock.patch.object(loop, "fid", side_effect=fid_reply) as fid, \
                     mock.patch("builtins.print") as output:
                    body = loop.file_leftovers(tmp, "agent:builder", "FID-source", report)
                self.assertEqual(body.read_bytes(), (text if expected is None else expected).encode())
                self.assertEqual(report.read_bytes(), text.encode(), "keep the original report")
                if not titles: self.assertEqual(body, report)
                creates = [c.args[1:] for c in fid.call_args_list if c.args[1:3] == ("issue", "create")]
                self.assertEqual([a[a.index("--title") + 1] for a in creates], titles)
                self.assertEqual(fid.call_count, 3 * len(titles))
                logs = [c.args[0] for c in output.call_args_list if c.args[0].startswith("left over: kept")]
                self.assertEqual(logs, [f"left over: kept {kept} line{'s' if kept != 1 else ''} in the PR body (FID-source)"] if kept else [])

    def test_detail_and_retry_keys_survive_prose_and_repeated_sections(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "report.md"
            report.write_text("## Left over\n- Task\n  Detail.\n\n  More detail.\n")
            with mock.patch.dict(os.environ, {"LOOP_BACKLOG_EPIC": "FID-backlog"}), \
                 mock.patch.object(loop, "fid", return_value={"issue": {"id": "FID-new"}}) as fid:
                loop.file_leftovers(tmp, "agent:builder", "FID-source", report)
                original_calls = fid.call_args_list[:]
                fid.reset_mock()
                report.write_text("## Left over\nBefore.\n- Task\n  Detail.\n\n  More detail.\nAfter.\n## Left over\n- Task\n  Detail.\n\n  More detail.\n")
                body = loop.file_leftovers(tmp, "agent:builder", "FID-source", report)
            self.assertEqual(fid.call_args_list, original_calls)
            self.assertEqual(original_calls[0].args[1:3], ("issue", "create"))
            self.assertIn("Task Detail.  More detail.", original_calls[1].args)
            self.assertEqual(body.read_text().count("- `FID-new`: Task\n  Detail.\n  \n  More detail."), 2)

    def test_v010_keys_resume_an_indented_first_item(self):
        # Requests captured from main's v0.1.0 filer for the report below.
        # Literal keys pin upgrades independently of the current key builder.
        keys = (
            "loop-leftover-b466235fcc81441e2dd86111af0632245b1303a89481555b4c8bc93accd16e73-create",
            "loop-leftover-b466235fcc81441e2dd86111af0632245b1303a89481555b4c8bc93accd16e73-criterion",
            "loop-leftover-b466235fcc81441e2dd86111af0632245b1303a89481555b4c8bc93accd16e73-link",
            "loop-leftover-5989bc0b210671990c799e509bec55c6eaed755092e0f78b4ee2f0eff26df713-create",
            "loop-leftover-5989bc0b210671990c799e509bec55c6eaed755092e0f78b4ee2f0eff26df713-criterion",
            "loop-leftover-5989bc0b210671990c799e509bec55c6eaed755092e0f78b4ee2f0eff26df713-link",
        )
        legacy_requests = []
        for index, (title, criterion, issue) in enumerate((
            ("First task", "First task Detail.", "FID-first"),
            ("Second task", "Second task", "FID-second"),
        )):
            legacy_requests.extend((
                ("issue", "create", "--kind", "task", "--lane", "standard", "--title", title,
                 "--epic", "FID-backlog", "--actor", "agent:builder", "--idempotency-key", keys[3 * index]),
                ("issue", "ac", "add", issue, "--ordinal", "1", "--text", criterion,
                 "--actor", "agent:builder", "--idempotency-key", keys[3 * index + 1]),
                ("link", "add", issue, "discovered_from", "FID-source", "--from-type", "issue", "--to-type", "issue",
                 "--actor", "agent:builder", "--idempotency-key", keys[3 * index + 2]),
            ))
        original = "## Left over\n  - First task\n  Detail.\n- Second task\n"
        for stop_after in range(7):
            with self.subTest(stop_after=stop_after), tempfile.TemporaryDirectory() as tmp:
                # Seed the journal with the old filer's writes before its lost reply.
                recorded = {args[-1]: args for args in legacy_requests[:stop_after]}
                report = Path(tmp) / "report.md"
                report.write_text(original + "Keep this note.\n")
                def fid_reply(cwd, *args):
                    key = args[-1]
                    if key in recorded: self.assertEqual(recorded[key], args)
                    recorded[key] = args
                    return {"issue": {"id": "FID-first" if "First task" in args else "FID-second"}}
                with mock.patch.dict(os.environ, {"LOOP_BACKLOG_EPIC": "FID-backlog"}), \
                     mock.patch.object(loop, "fid", side_effect=fid_reply) as fid:
                    body = loop.file_leftovers(tmp, "agent:builder", "FID-source", report)
                self.assertEqual([call.args[1:] for call in fid.call_args_list], legacy_requests)
                self.assertEqual(list(recorded.values()), legacy_requests)
                self.assertEqual(body.read_text(), "## Left over\n\n- `FID-first`: First task\n  Detail.\n- `FID-second`: Second task\n\nKeep this note.\n")

    def test_fences_keep_literal_none_and_inline_spans_do_not_hide_tasks(self):
        examples = (
            "```text\nNone.\n- Example only\n```\n",
            "~~~text~\nNone.\n- Example only\n~~~\n",
            "~~~~text\nNone.\n```\n- Example only\n~~~\n~~~~~\n",
            "````text\nNone.\n~~~\n- Example only\n```\n`````\n",
        )
        for example in examples:
            with self.subTest(example=example), tempfile.TemporaryDirectory() as tmp:
                report = Path(tmp) / "report.md"
                report.write_text("## Left over\n" + example + "- First task\n  ```see code```\n- Second task\nNone.\n")
                def fid_reply(cwd, *args):
                    return {"issue": {"id": "FID-first" if "First task" in args else "FID-second"}}
                with mock.patch.dict(os.environ, {"LOOP_BACKLOG_EPIC": "FID-backlog"}), \
                     mock.patch.object(loop, "fid", side_effect=fid_reply) as fid:
                    body = loop.file_leftovers(tmp, "agent:builder", "FID-source", report)
                creates = [c.args[c.args.index("--title") + 1] for c in fid.call_args_list if c.args[1:3] == ("issue", "create")]
                criteria = [c.args[c.args.index("--text") + 1] for c in fid.call_args_list if c.args[1:4] == ("issue", "ac", "add")]
                self.assertEqual(creates, ["First task", "Second task"])
                self.assertEqual(criteria, ["First task ```see code```", "Second task"])
                self.assertEqual(body.read_text(), "## Left over\n\n- `FID-first`: First task\n  ```see code```\n- `FID-second`: Second task\n\n" + example)

    def test_unfileable_items_stay_in_body_before_any_write(self):
        # Limits observed from fid CLI refusals: 512/4096 UTF-8 bytes and
        # no embedded ASCII controls. NUL also cannot enter subprocess argv.
        for rejected in (
            "- Bad\ttitle\n", "- Bad detail\n  Contains\ta tab.\n",
            "- Bad\x00title\n", "- Bad detail\n  Contains\x00NUL.\n",
            "- Bad\x7ftitle\n", "- " + "é" * 256 + "x\n",
            "- Bad\n  " + "é" * 2046 + "x\n",
            "- Bad detail\r\n  Contains\ta tab.  \r\n",
        ):
            for mixed in (False, True):
                with self.subTest(rejected=rejected[:60], mixed=mixed), tempfile.TemporaryDirectory() as tmp:
                    report = Path(tmp) / "report.md"
                    text = "## Left over\n" + ("- First\n" if mixed else "") + rejected + ("- Second\n" if mixed else "")
                    report.write_text(text)
                    def fid_reply(cwd, *args):
                        return {"issue": {"id": "FID-first" if "First" in args else "FID-second"}}
                    with mock.patch.dict(os.environ, {"LOOP_BACKLOG_EPIC": "FID-backlog"}), \
                         mock.patch.object(loop, "fid", side_effect=fid_reply) as fid, \
                         mock.patch("builtins.print") as output:
                        body = loop.file_leftovers(tmp, "agent:builder", "FID-source", report)
                    creates = [c.args[c.args.index("--title") + 1] for c in fid.call_args_list if c.args[1:3] == ("issue", "create")]
                    self.assertEqual(creates, ["First", "Second"] if mixed else [])
                    self.assertEqual(fid.call_count, 6 if mixed else 0)
                    expected = "## Left over\n\n- `FID-first`: First\n- `FID-second`: Second\n\n" + rejected if mixed else text
                    self.assertEqual(body.read_bytes(), expected.encode())
                    self.assertEqual(report.read_bytes(), text.encode())
                    if not mixed: self.assertEqual(body, report)
                    logs = [c.args[0] for c in output.call_args_list if c.args[0].startswith("left over: kept")]
                    count = len(rejected.splitlines())
                    self.assertEqual(logs, [f"left over: kept {count} line{'s' if count != 1 else ''} in the PR body (FID-source)"])

    def test_fid_text_boundaries_are_filed_and_operational_errors_still_stop(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "report.md"
            title = "é" * 256
            detail = "x" * 3583
            report.write_text("## Left over\n- " + title + "\n  " + detail + "\n")
            with mock.patch.dict(os.environ, {"LOOP_BACKLOG_EPIC": "FID-backlog"}), \
                 mock.patch.object(loop, "fid", return_value={"issue": {"id": "FID-new"}}) as fid:
                body = loop.file_leftovers(tmp, "agent:builder", "FID-source", report)
            self.assertEqual(fid.call_count, 3)
            self.assertIn(title, fid.call_args_list[0].args)
            self.assertIn(title + " " + detail, fid.call_args_list[1].args)
            self.assertIn("- `FID-new`: " + title, body.read_text())
            for fail_at in range(3):
                with self.subTest(fail_at=fail_at), \
                     mock.patch.dict(os.environ, {"LOOP_BACKLOG_EPIC": "FID-backlog"}), \
                     mock.patch.object(loop, "fid", side_effect=[{"issue": {"id": "FID-new"}}] * fail_at + [RuntimeError("operational refusal")]):
                    with self.assertRaisesRegex(RuntimeError, "operational refusal"):
                        loop.file_leftovers(tmp, "agent:builder", "FID-source", report)

    def test_filing_and_restarts(self):
        for stop_after in (None, 1, 2, 3, 4, 5, 6):
            with self.subTest(stop_after=stop_after), tempfile.TemporaryDirectory() as tmp:
                report = Path(tmp) / "report.md"
                original = "Report\n\n## Left over\n- First task\n  Keep `details`.\n- Second task\n\n## Rollback\nRevert.\n"
                report.write_text(original)
                recorded = {}
                def fid_reply(cwd, *args):
                    key = args[args.index("--idempotency-key") + 1]
                    if key in recorded:
                        self.assertEqual(recorded[key][0], args)
                        return recorded[key][1]
                    result = {"issue": {"id": "FID-first" if "First task" in args else "FID-second"}} if args[:2] == ("issue", "create") else {}
                    recorded[key] = (args, result)
                    if len(recorded) == stop_after:
                        raise RuntimeError("lost reply after durable write")
                    return result
                with mock.patch.dict(os.environ, {"LOOP_BACKLOG_EPIC": "FID-backlog"}), mock.patch.object(loop, "fid", side_effect=fid_reply):
                    if stop_after:
                        with self.assertRaisesRegex(RuntimeError, "lost reply"):
                            loop.file_leftovers(tmp, "agent:builder", "FID-source", report)
                    body = loop.file_leftovers(tmp, "agent:builder", "FID-source", report)
                    self.assertEqual(loop.file_leftovers(tmp, "agent:builder", "FID-source", report).read_text(), body.read_text())
                    # A fresh session/report path and changed ordering still reuse the tasks.
                    resumed = Path(tmp) / "resumed"
                    resumed.mkdir()
                    fresh = resumed / "report.md"
                    fresh.write_text("## Left over\n- Second task\n- First task\n  Keep `details`.\n")
                    loop.file_leftovers(tmp, "agent:builder", "FID-source", fresh)
                self.assertEqual(len(recorded), 6)
                self.assertEqual(report.read_text(), original, "keep the builder's original report")
                self.assertIn("- `FID-first`: First task\n  Keep `details`.", body.read_text())
                self.assertIn("- `FID-second`: Second task", body.read_text())
                self.assertTrue(body.read_text().endswith("## Rollback\nRevert.\n"))
                creates = [a for a, _ in recorded.values() if a[:2] == ("issue", "create")]
                self.assertEqual(len(creates), 2)
                for args in creates:
                    for flag, value in (("--kind", "task"), ("--lane", "standard"), ("--actor", "agent:builder"), ("--epic", "FID-backlog")):
                        self.assertEqual(args[args.index(flag) + 1], value)
                criteria = [a for a, _ in recorded.values() if a[:3] == ("issue", "ac", "add")]
                self.assertEqual({a[a.index("--text") + 1] for a in criteria}, {"First task Keep `details`.", "Second task"})
                links = [a for a, _ in recorded.values() if a[:2] == ("link", "add")]
                self.assertEqual({a[2:5] for a in links}, {("FID-first", "discovered_from", "FID-source"), ("FID-second", "discovered_from", "FID-source")})

    def test_configuration_and_no_leftovers(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "report.md"
            for text in ("Report\n", "## Left over\nNone.\n"):
                report.write_text(text)
                with mock.patch.object(loop, "fid") as fid:
                    self.assertEqual(loop.file_leftovers(tmp, "agent:builder", "FID-source", report).read_text(), text)
                fid.assert_not_called()
            report.write_text("## Left over\n- Task\n")
            for actor, epic in (("human:mark", "FID-backlog"), ("agent:builder", "")):
                with self.subTest(actor=actor, epic=epic), mock.patch.dict(os.environ, {"LOOP_BACKLOG_EPIC": epic}), mock.patch.object(loop, "fid") as fid:
                    with self.assertRaisesRegex(RuntimeError, "agent|LOOP_BACKLOG_EPIC"):
                        loop.file_leftovers(tmp, actor, "FID-source", report)
                    fid.assert_not_called()

    def test_unset_backlog_stops_before_filing(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "report.md"
            report.write_text("## Left over\n- Task\n")
            with mock.patch.dict(os.environ), mock.patch.object(loop, "fid") as fid:
                os.environ.pop("LOOP_BACKLOG_EPIC", None)
                with self.assertRaisesRegex(RuntimeError, "LOOP_BACKLOG_EPIC"):
                    loop.file_leftovers(tmp, "agent:builder", "FID-source", report)
                fid.assert_not_called()

    def test_command_reply_guards(self):
        cases = [
            (("issue", "create"), "issue.create", {"issue": {"id": "FID-new"}}),
            (("issue", "ac", "add", "FID-new"), "issue.ac.add", {"acceptance_criterion": {"id": "AC-new", "issue_id": "FID-new", "ordinal": 1, "text": "Task"}}),
            (("link", "add", "FID-new", "discovered_from", "FID-source"), "link.add", {"link": {"from_type": "issue", "from_id": "FID-new", "relation": "discovered_from", "to_type": "issue", "to_id": "FID-source"}}),
        ]
        for args, operation, result in cases:
            for variant in ("valid", "wrong-operation", "missing-field"):
                with self.subTest(operation=operation, variant=variant):
                    payload = json.loads(json.dumps(result))
                    if variant == "missing-field":
                        nested = next(iter(payload.values()))
                        del nested[next(iter(nested))]
                    reply = {"contract_version": "fid-cli.v2", "ok": True,
                             "operation": "task.start" if variant == "wrong-operation" else operation, "result": payload}
                    with mock.patch.object(loop.sp, "run", return_value=subprocess.CompletedProcess([], 0, json.dumps(reply), "")):
                        if variant == "valid":
                            self.assertEqual(loop.fid(".", *args), result)
                        else:
                            with self.assertRaises(RuntimeError): loop.fid(".", *args)


if __name__ == "__main__":
    unittest.main()
