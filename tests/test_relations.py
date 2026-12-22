import io
import json
import shutil
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from tools import wiki


class RelationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        shutil.copytree(wiki.ROOT / "examples/booking", self.root, dirs_exist_ok=True)
        self.source = self.root / "sources/S-002.md"
        self.issues = json.loads((self.root / "issues.json").read_text())

    def append(self, path, text):
        with path.open("a") as f:
            f.write("\n## 관계\n- " + text + "\n")

    def test_challenge_triggers_review_not_citation(self):
        self.append(self.source, "contradicts [K-001](../knowledge/K-001.md)")
        keys, edges = wiki.records(self.root)
        self.assertEqual(wiki.impact(wiki.load(self.root), ["S-002"]), {"S-002", "K-001", "D-001"})
        out = io.StringIO()
        with redirect_stdout(out):
            wiki.usage(keys, edges, ["S-002"], self.issues)
        self.assertIn("인용 결정 0건", out.getvalue())
        self.assertIn("인용 업무 1건 #13", out.getvalue())

    def test_previous_invalidation_is_still_checked_after_removal(self):
        old = self.source.read_text()
        self.append(self.source, "invalidates [K-001](../knowledge/K-001.md)")
        def git(*args):
            return subprocess.check_output(["git", *args], cwd=self.root, text=True).strip()
        git("init", "-q")
        git("add", "sources")
        git("-c", "user.name=test", "-c", "user.email=test@example.invalid",
            "commit", "--no-gpg-sign", "-qm", "fixture")
        self.source.write_text(old)
        graph = wiki.load(self.root)
        self.assertNotIn("K-001", wiki.impact(graph, ["S-002"]))
        wiki.include_previous(graph, ["S-002"], git("rev-parse", "HEAD"), self.root)
        self.assertIn("D-001", wiki.impact(graph, ["S-002"]))

    def test_replacement_direction_and_cycle(self):
        self.append(self.source, "supersedes [S-001](S-001.md)")
        graph = wiki.load(self.root)
        self.assertIn("D-001", wiki.impact(graph, ["S-002"]))
        self.assertNotIn("S-002", wiki.impact(graph, ["S-001"]))
        self.append(self.root / "sources/S-001.md", "supersedes [S-002](S-002.md)")
        with self.assertRaisesRegex(ValueError, "순환"):
            wiki.load(self.root)

    def test_derivation(self):
        first = self.root / "knowledge/K-001.md"
        other = self.root / "knowledge/K-002.md"
        other.write_text(first.read_text().replace("S-001", "S-002"))
        self.append(other, "derived_from [K-001](K-001.md)")
        self.assertIn("K-002", wiki.impact(wiki.load(self.root), ["S-001"]))
        self.assertNotIn("K-001", wiki.impact(wiki.load(self.root), ["S-002"]))

    def test_unknown_or_wrong_relation(self):
        for rel in ("claims", "supersedes", "derived_from"):
            with self.subTest(rel=rel):
                initial = self.source.read_text()
                self.append(self.source, rel + " [K-001](../knowledge/K-001.md)")
                with self.assertRaisesRegex(ValueError, "허용되지 않는"):
                    wiki.load(self.root)
                self.source.write_text(initial)

    def test_rationale_required(self):
        self.source.write_text("# 문서\n## 원문\n가상\n")
        with self.assertRaisesRegex(ValueError, "출처 평가"):
            wiki.load(self.root)

    def test_dependency_chain_stops_at_closed_task(self):
        for n in (14, 15, 16, 17):
            prev = 12 if n == 14 else n - 1
            self.issues.append(dict(number=n, state="closed" if n == 16 else "open",
                                    body=f"## 근거\nS-002\n## 선행 업무\n- #{prev}"))
        out = io.StringIO()
        with redirect_stdout(out):
            wiki.report(wiki.load(self.root), ["S-001"], self.issues)
        self.assertIn("검토 후보 #15 · 선행 업무 #14", out.getvalue())
        self.assertNotIn("검토 후보 #17", out.getvalue())

    def test_unique_usage_includes_completed_tasks(self):
        self.issues[0].update(state="closed", body="## 근거\nK-001 D-001")
        self.issues += [self.issues[0], dict(self.issues[1], number=14, pull_request={})]
        out = io.StringIO()
        with redirect_stdout(out):
            keys, edges = wiki.records(self.root)
            wiki.usage(keys, edges, ["S-001"], self.issues)
        self.assertIn("인용 결정 1건 D-001", out.getvalue())
        self.assertIn("인용 업무 2건 #11 #12", out.getvalue())
