import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path

from engine import wiki
from viewer import build


class ViewerTests(unittest.TestCase):
    def test_domains_and_links(self):
        system = build.snapshot(wiki.SYSTEM, "팀 위키")
        sample = build.example(wiki.FACTORY, "실습")
        self.assertFalse(system["sample"])
        self.assertTrue(sample["sample"])
        self.assertNotIn("K-102", system["dependencies"])
        self.assertNotIn("K-201", sample["dependencies"])
        for group in (system, sample, build.example(wiki.DEMO, "예약")):
            ids = {n["id"] for n in group["nodes"]}
            self.assertEqual(ids, group["dependencies"].keys())
            for a, b, _ in group["links"]:
                self.assertTrue({a, b} <= ids)
        self.assertIn(["#4", "#5", "선행 업무"], sample["links"])
        self.assertIn(["K-206", "K-201", "시각화"], system["links"])
        self.assertIn(["S-201", "K-201", "뒷받침"], system["links"])
        self.assertNotIn(["K-201", "K-206", "시각화"], system["links"])

    def test_field_impact_matches_engine(self):
        data = build.example(wiki.FACTORY, "실습")
        reached = wiki.impact({k: set(v) for k, v in data["dependencies"].items()},
                              ["K-102.minSupportRatio"])
        self.assertEqual(reached, {"K-102.minSupportRatio", "K-102", "PR-9/support", "#4", "#5"})

    def test_inline_script_escape_and_local_only(self):
        malicious = '</script><script>alert("XSS")</script>'
        page = build.bundle([build.snapshot(wiki.SYSTEM, malicious)])
        self.assertNotIn(malicious, page)
        self.assertNotIn('<script src=', page)
        payload = re.search(r'<script id="payload" type="application/json">(.*?)</script>', page)
        assert payload
        self.assertEqual(json.loads(payload.group(1))[0]["name"], malicious)

    def test_no_private_files_and_no_automatic_github_fetch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(wiki.DEMO, root, dirs_exist_ok=True)
            (root / "private.md").write_text("PRIVATE-MARKER")
            data = build.snapshot(root, "예약")
            self.assertNotIn("PRIVATE-MARKER", json.dumps(data))
            self.assertFalse(any(n["kind"] in {"decision", "task"} for n in data["nodes"]))

    def test_closed_task_is_visible_but_stops_impact(self):
        tasks = [{"number": 1, "state":"closed", "body":"## 근거\nK-001"},
                 {"number": 2, "state":"open", "blocked_by":[1]}]
        group = build.snapshot(wiki.DEMO, "예약", tasks)
        self.assertIn("#1", group["dependencies"])
        self.assertEqual(group["dependencies"]["#1"], [])
        self.assertEqual(group["dependencies"]["#2"], [])

    def test_blank_template(self):
        group = build.snapshot(wiki.ENGINE.parent / "templates/project", "시작")
        self.assertEqual(group["nodes"], [])

    def test_pilot_pr_is_validated_separately(self):
        pr = json.loads((wiki.FACTORY / "pulls.json").read_text())[0]
        group = build.snapshot(wiki.SYSTEM, "시스템", pulls=[pr])
        self.assertNotIn("PR-9/support", group["dependencies"])
        pr["body"] = pr["body"].replace("minSupportRatio", "missing")
        with self.assertRaisesRegex(ValueError, "미등록"):
            build.snapshot(wiki.SYSTEM, "시스템", pulls=[pr])
