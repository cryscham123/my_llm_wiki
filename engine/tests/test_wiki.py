import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from engine import wiki

DEMO = wiki.DEMO


class WikiTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "project"
        shutil.copytree(DEMO, self.root)

    def test_transitive_impact(self):
        graph = wiki.load(self.root)
        wiki.gh.attach(graph, self.root, json.loads((self.root / "pulls.json").read_text()), [])
        self.assertEqual(wiki.impact(graph, ["S-001"]), {"S-001", "K-001", "K-001.needsApproval", "PR-8/mail"})
        self.assertEqual(wiki.impact(graph, ["PR-8/mail"]), {"PR-8/mail"})

    def test_missing_source(self):
        (self.root / "sources/S-001.md").unlink()
        with self.assertRaisesRegex(ValueError, "존재하지 않는 근거"):
            wiki.load(self.root)

    def test_wrong_path(self):
        path = self.root / "sources/S-001.md"
        path.write_text(path.read_text() + "\n## 관계\n- supersedes [S-002](S-001.md)\n")
        with self.assertRaisesRegex(ValueError, "잘못된 링크"):
            wiki.load(self.root)

    def test_missing_section(self):
        path = self.root / "knowledge/K-001.json"
        path.write_text(path.read_text().replace("scope", "description"))
        with self.assertRaisesRegex(ValueError, "필수 항목"):
            wiki.load(self.root)

    def test_issue_filter(self):
        issues = json.loads((self.root / "issues.json").read_text())
        issues.extend([dict(issues[0], state="closed", number=14),
                       dict(issues[1], pull_request={}, number=15),
                       {"number": 16, "state": "open", "body": "## 근거\r\nK-001에 따름"},
                       {"number": 17, "state": "open", "body": "## 근거\nS-002\n## 기타\nK-001"}])
        output = io.StringIO()
        graph = wiki.load(self.root)
        wiki.gh.attach(graph, self.root, json.loads((self.root / "pulls.json").read_text()), issues)
        with redirect_stdout(output):
            wiki.report(graph, {"S-001"}, issues)
        self.assertEqual([num for num in range(11, 18) if f"#{num}" in output.getvalue()],
                         [11, 12, 16])

    def test_cli(self):
        command = [sys.executable, str(wiki.ENGINE / "wiki.py"),
                   "impact", "--demo", "S-001"]
        result = subprocess.check_output(command, text=True)
        self.assertIn("#11", result)
        self.assertIn("#12", result)
        self.assertNotIn("#13", result)

    def test_unknown_id(self):
        with self.assertRaisesRegex(ValueError, "S-999"):
            wiki.impact(wiki.load(self.root), ["S-999"])

    def test_cycle_terminates(self):
        graph = {"K-001": {"PR-8/mail"}, "PR-8/mail": {"K-001"}}
        self.assertEqual(wiki.impact(graph, {"K-001"}), set(graph))
