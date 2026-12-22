import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from engine import github_links as gh, wiki


class GitHubTests(unittest.TestCase):
    def test_ignore_unmerged_and_other_base(self):
        pr = json.loads((wiki.DEMO / "pulls.json").read_text())[0]
        pulls = [dict(pr, merged_at=None), dict(pr, base={"ref": "staging"})]
        self.assertEqual(gh.decisions(pulls, wiki.load(wiki.DEMO)), {})

    def test_invalid_merged_ref(self):
        pr = json.loads((wiki.DEMO / "pulls.json").read_text())[0]
        pr["body"] = pr["body"].replace("needsApproval", "unknown")
        with self.assertRaisesRegex(ValueError, "미등록"):
            gh.decisions([pr], wiki.load(wiki.DEMO))

    def test_partial_match_must_not_broaden_scope(self):
        issue = {"body": "## 근거\nK-001.unknown PR-8/mail\n<!-- S-001 -->\n## 기타\nK-002"}
        self.assertEqual(gh.issue_refs(issue), {"K-001.unknown", "PR-8/mail"})

    @patch("engine.github_links.subprocess.check_output")
    def test_paginated_native_dependencies(self, mock):
        row = {"number": 10, "body": "## 근거\nK-001", "state": "open"}
        other = dict(row, number=11, issue_dependencies_summary={"blocked_by": 0})
        same = {"number": 11, "repository_url": "https://api.github.com/repos/owner/wiki"}
        foreign = {"number": 20, "repository_url": "https://api.github.com/repos/other/wiki"}
        mock.side_effect = [json.dumps([row]) + "\n" + json.dumps([other, {"pull_request": {}}]),
                            json.dumps([same, foreign]), "[]"]
        issues, pulls = gh.github("owner/wiki")
        self.assertEqual([item["blocked_by"] for item in issues], [[11], []])
        self.assertIn("dependencies/blocked_by", mock.call_args_list[1].args[0][-1])
        self.assertEqual(pulls, [])

    def test_old_issue_resolves_from_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            def git(*args):
                return subprocess.check_output(["git", *args], cwd=tmp)
            git("init", "-q")
            path = Path(tmp) / "decisions/D-123.md"
            path.parent.mkdir()
            path.write_text("## 근거\n- [K-001](../knowledge/K-001.md)")
            git("add", ".")
            for _ in range(2):
                git("-c", "user.name=test", "-c", "user.email=test@example.invalid",
                    "commit", "--no-gpg-sign", "-qm", "fixture")
                if path.exists():
                    path.unlink()
                    git("add", "-u")
            graph = wiki.load(wiki.DEMO)
            gh.attach(graph, tmp, [], [{"body": "## 근거\nD-123"}])
            self.assertIn("D-123", wiki.impact(graph, ["S-001"]))

    def test_proposal_does_not_count_as_adopted(self):
        proposed = {"number": 33, "body": "## 결정 근거\n- check | K-001 | 검토한다."}
        graph = wiki.load(wiki.DEMO)
        self.assertEqual(gh.decision_refs(proposed, graph), {"PR-33/check": {"K-001"}})
        self.assertNotIn("PR-33/check", graph)
        self.assertEqual(gh.decisions([proposed], graph), {})

    def test_template_does_not_register_decisions(self):
        template = (wiki.ROOT / ".github/pull_request_template.md").read_text()
        self.assertEqual(gh.decision_refs({"number": 34, "body": template}, {}), {})
