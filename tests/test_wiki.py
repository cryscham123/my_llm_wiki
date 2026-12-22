import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from tools import wiki

DEMO = wiki.ROOT / "examples/booking"


class WikiTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "project"
        shutil.copytree(DEMO, self.root)

    def test_transitive_impact(self):
        graph = wiki.load(self.root)
        self.assertEqual(wiki.impact(graph, ["S-001"]), {"S-001", "K-001", "D-001"})
        self.assertEqual(wiki.impact(graph, ["D-001"]), {"D-001"})

    def test_missing_source(self):
        (self.root / "sources/S-001.md").unlink()
        with self.assertRaisesRegex(ValueError, "존재하지 않는 근거"):
            wiki.load(self.root)

    def test_wrong_path(self):
        path = self.root / "knowledge/K-001.md"
        path.write_text(path.read_text().replace("S-001.md", "S-002.md"))
        with self.assertRaisesRegex(ValueError, "잘못된 링크"):
            wiki.load(self.root)

    def test_missing_section(self):
        path = self.root / "knowledge/K-001.md"
        path.write_text(path.read_text().replace("## 적용 조건", "## 설명"))
        with self.assertRaisesRegex(ValueError, "적용 조건"):
            wiki.load(self.root)

    def test_issue_filter(self):
        issues = json.loads((self.root / "issues.json").read_text())
        issues.extend([dict(issues[0], state="closed", number=14),
                       dict(issues[1], pull_request={}, number=15),
                       {"number": 16, "body": "## 근거\r\nK-001에 따름"},
                       {"number": 17, "body": "## 근거\nS-002\n## 기타\nK-001"}])
        output = io.StringIO()
        with redirect_stdout(output):
            wiki.report(wiki.load(self.root), {"S-001"}, issues)
        self.assertEqual([num for num in range(11, 18) if f"#{num}" in output.getvalue()],
                         [11, 12, 16])

    def test_changed_files_cli(self):
        paths = self.root / "changes"
        paths.write_bytes(b"README.md\0sources/S-001.md\0")
        command = [sys.executable, str(wiki.ROOT / "tools/wiki.py"),
                   "impact", "--demo", "--changed-files", str(paths)]
        result = subprocess.check_output(command, text=True)
        self.assertIn("#11", result)
        self.assertIn("#12", result)
        self.assertNotIn("#13", result)

    def test_unknown_id(self):
        with self.assertRaisesRegex(ValueError, "S-999"):
            wiki.impact(wiki.load(self.root), ["S-999"])

    def test_cycle_terminates(self):
        graph = {"K-001": {"D-001"}, "D-001": {"K-001"}}
        self.assertEqual(wiki.impact(graph, {"K-001"}), set(graph))
