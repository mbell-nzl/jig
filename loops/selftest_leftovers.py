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

    def test_invalid_report_stops_before_filing(self):
        for section in ("Unexpected prose", "- ", "None.\n- Task", "- Task\n## Left over\n- Another"):
            with self.subTest(section=section), tempfile.TemporaryDirectory() as tmp:
                report = Path(tmp) / "report.md"
                report.write_text("## Left over\n" + section + "\n")
                with mock.patch.object(loop, "fid") as fid:
                    with self.assertRaisesRegex(RuntimeError, "Left over"):
                        loop.file_leftovers(tmp, "agent:builder", "FID-source", report)
                fid.assert_not_called()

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
