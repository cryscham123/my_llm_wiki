"""Exercise project data without importing robot software or changing settings."""
import io
import json
import shutil
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from engine import wiki


class SmartFactoryTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for folder in ["knowledge", "sources"]:
            shutil.copytree(wiki.FACTORY / folder, self.root / folder)
        shutil.copy(wiki.FACTORY / "ontology.json", self.root)
        self.policy = self.root / "knowledge/K-102.json"

    def test_independent_evidence_paths(self):
        graph = wiki.load(self.root)
        self.assertEqual(wiki.impact(graph, ["S-101"]) & {"K-101", "K-102", "K-103"}, {"K-101"})
        self.assertEqual(wiki.impact(graph, ["S-102"]) & {"K-101", "K-102", "K-103"}, {"K-102", "K-103"})

    def test_actual_diff_and_task_boundary(self):
        def git(*args):
            return subprocess.check_output(["git", *args], cwd=self.root, text=True).strip()
        git("init", "-q")
        git("add", ".")
        git("-c", "user.name=test", "-c", "user.email=test@example.invalid",
            "commit", "--no-gpg-sign", "-qm", "fixture")
        base = git("rev-parse", "HEAD")
        data = json.loads(self.policy.read_text())
        self.policy.write_text(json.dumps(data, sort_keys=True))
        docs, edges = wiki.model.records(self.root)
        self.assertFalse(wiki.changes(self.root, base, docs, wiki.model.dependencies(docs, edges)))
        props = data["properties"]
        props["minSupportRatio"] = 0.8 if props["minSupportRatio"] != 0.8 else 0.7
        self.policy.write_text(json.dumps(data))
        docs, edges = wiki.model.records(self.root)
        graph = wiki.model.dependencies(docs, edges)
        changed = wiki.changes(self.root, base, docs, graph)
        self.assertEqual(changed, {"K-102.minSupportRatio"})
        graph.update(wiki.gh.decisions([{
            "number": 9, "merged_at": "2026-12-22T00:00:00Z", "base": {"ref": "main"},
            "body": "## 결정 근거\n- support | K-102.minSupportRatio | 지지율\n- volume | K-103.width | 부피"
        }], graph))
        refs = ["K-102.minSupportRatio", "K-102.minGap", "PR-9/volume", "PR-9/support", "K-102", "K-101"]
        issues = [dict(number=i, state="open", body=f"## 근거\n{ref}") for i, ref in enumerate(refs, 1)]
        issues.append(dict(number=7, state="open", body="## 근거\nK-101", blocked_by=[4]))
        out = io.StringIO()
        with redirect_stdout(out):
            wiki.report(graph, changed, issues)
        self.assertEqual([i for i in range(1, 8) if f"검토 후보 #{i} " in out.getvalue()], [1, 4, 5, 7])

    def test_schema_validation(self):
        for name, value in (("minSupportRatio", 1.1), ("minGap", -1), ("minSupportRatio", False),
                            ("centerInSupportHull", 1), ("minGap", "30mm"), ("minGapp", 2)):
            with self.subTest(name=name, value=value):
                data = json.loads((wiki.FACTORY / "knowledge/K-102.json").read_text())
                data["properties"][name] = value
                self.policy.write_text(json.dumps(data))
                with self.assertRaises(ValueError):
                    wiki.load(self.root)

    def test_reject_missing_or_mistyped_target(self):
        for refs in ({}, {"appliesTo": ["K-101"]}, {"appliesTo": ["K-999"]}):
            data = json.loads(self.policy.read_text())
            data["relations"] = refs
            self.policy.write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                wiki.load(self.root)

    def test_reject_status_copy_and_duplicate_keys(self):
        original = self.policy.read_text()
        for extra in ('"status":"Ready"', '"id":"K-102"'):
            self.policy.write_text("{" + extra + "," + original[1:])
            with self.assertRaises(ValueError):
                wiki.load(self.root)
