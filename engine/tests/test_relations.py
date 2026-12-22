import io
import json
import shutil
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from engine import wiki


class RelationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        shutil.copytree(wiki.DEMO, self.root, dirs_exist_ok=True)
        self.source = self.root / "sources/S-002.md"
        self.issues = json.loads((self.root / "issues.json").read_text())

        self.pulls = json.loads((self.root / "pulls.json").read_text())

    def graph(self, citations=False):
        graph = wiki.model.dependencies(*wiki.model.records(self.root), citations_only=citations)
        wiki.gh.attach(graph, self.root, self.pulls, self.issues)
        return graph

    def append(self, path, text):
        with path.open("a") as f:
            f.write("\n## 관계\n- " + text + "\n")

    def test_challenge_triggers_review_not_citation(self):
        self.append(self.source, "contradicts [K-001](../knowledge/K-001.json)")
        self.assertEqual(wiki.impact(self.graph(), ["S-002"]), {"S-002", "K-001", "K-001.needsApproval", "PR-8/mail"})
        out = io.StringIO()
        with redirect_stdout(out):
            wiki.usage(self.graph(True), ["S-002"], self.issues, self.pulls)
        self.assertIn("인용 결정 0건", out.getvalue())
        self.assertIn("인용 업무 1건 #13", out.getvalue())

    def test_previous_invalidation_is_still_checked_after_removal(self):
        old = self.source.read_text()
        self.append(self.source, "invalidates [K-001](../knowledge/K-001.json)")
        def git(*args):
            return subprocess.check_output(["git", *args], cwd=self.root, text=True).strip()
        git("init", "-q")
        git("add", "sources")
        git("-c", "user.name=test", "-c", "user.email=test@example.invalid",
            "commit", "--no-gpg-sign", "-qm", "fixture")
        self.source.write_text(old)
        graph = self.graph()
        self.assertNotIn("K-001", wiki.impact(graph, ["S-002"]))
        wiki.changes(self.root, git("rev-parse", "HEAD"), wiki.model.records(self.root)[0], graph)
        self.assertIn("PR-8/mail", wiki.impact(graph, ["S-002"]))

    def test_replacement_direction_and_cycle(self):
        self.append(self.source, "supersedes [S-001](S-001.md)")
        graph = self.graph()
        self.assertIn("PR-8/mail", wiki.impact(graph, ["S-002"]))
        self.assertNotIn("S-002", wiki.impact(graph, ["S-001"]))
        self.append(self.root / "sources/S-001.md", "supersedes [S-002](S-002.md)")
        with self.assertRaisesRegex(ValueError, "순환"):
            self.graph()

    def test_derivation(self):
        first = self.root / "knowledge/K-001.json"
        other = self.root / "knowledge/K-002.json"
        entity = json.loads(first.read_text())
        entity.update(id="K-002", evidence=["S-002"], relations={"derived_from": ["K-001"]})
        other.write_text(json.dumps(entity))
        self.assertIn("K-002", wiki.impact(self.graph(), ["S-001"]))
        self.assertNotIn("K-001", wiki.impact(self.graph(), ["S-002"]))

    def test_unknown_or_wrong_relation(self):
        for rel in ("claims", "supersedes", "derived_from"):
            with self.subTest(rel=rel):
                initial = self.source.read_text()
                self.append(self.source, rel + " [K-001](../knowledge/K-001.json)")
                with self.assertRaisesRegex(ValueError, "허용되지 않는"):
                    self.graph()
                self.source.write_text(initial)

    def test_rationale_required(self):
        self.source.write_text("# 문서\n## 원문\n가상\n")
        with self.assertRaisesRegex(ValueError, "출처 평가"):
            self.graph()

    def test_dependency_chain_stops_at_closed_task(self):
        for n in (14, 15, 16, 17):
            prev = 12 if n == 14 else n - 1
            self.issues.append(dict(number=n, state="closed" if n == 16 else "open",
                                    body="## 근거\nS-002", blocked_by=[prev]))
        out = io.StringIO()
        with redirect_stdout(out):
            wiki.report(self.graph(), ["S-001"], self.issues)
        self.assertIn("검토 후보 #15 · 선행 업무 #14", out.getvalue())
        self.assertNotIn("검토 후보 #17", out.getvalue())

    def test_unique_usage_includes_completed_tasks(self):
        self.issues[0].update(state="closed", body="## 근거\nK-001 PR-8/mail")
        self.issues += [self.issues[0], dict(self.issues[1], number=14, pull_request={})]
        out = io.StringIO()
        with redirect_stdout(out):
            wiki.usage(self.graph(True), ["S-001"], self.issues, self.pulls)
        self.assertIn("인용 결정 1건 PR-8/mail", out.getvalue())
        self.assertIn("인용 업무 2건 #11 #12", out.getvalue())

    def test_previous_source_before_quality_sections(self):
        old = "# 지침\n## 원문\n내용\n## 관계\n- contradicts [K-001](../knowledge/K-001.md)"
        self.assertEqual(list(wiki.model.source_edges("S-002", old, historical=True)),
                         [wiki.model.Edge("S-002", "contradicts", "K-001")])
        self.source.write_text(old)
        with self.assertRaisesRegex(ValueError, "출처 평가"):
            self.graph()
