import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
INIT = ROOT / ".agents/skills/team-init/scripts/init.py"


class TeamInitTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)

    def run_init(self, target, *extra, ok=True):
        result = subprocess.run(
            [sys.executable, "-B", str(INIT), str(target), "--repo", "octo/alpha", *extra],
            cwd=ROOT, text=True, capture_output=True,
        )
        if ok and result.returncode:
            self.fail(result.stdout + result.stderr)
        return result

    @staticmethod
    def snapshot(root):
        rows = []
        for path in sorted(root.rglob("*")):
            rel = str(path.relative_to(root))
            if rel == ".git" or rel.startswith(".git/"):
                continue
            if path.is_symlink():
                rows.append((rel, "link", os.readlink(path)))
            elif path.is_file():
                rows.append((rel, "file", hashlib.sha256(path.read_bytes()).hexdigest()))
            else:
                rows.append((rel, "dir", ""))
        return rows

    def test_preview_is_read_only(self):
        target = self.base / "preview"
        self.run_init(target, "--name", "한글 이름")
        self.assertFalse(target.exists())

    def test_apply_builds_minimal_standalone_repository(self):
        target = self.base / "new"
        odd_name = '$(touch OWNED); "한글 이름"'
        self.run_init(target, "--name", odd_name, "--apply")
        for path in (".git", "ontology.json", "knowledge/.gitkeep", "sources/.gitkeep",
                     "engine", "viewer", "AGENTS.md", ".github/workflows/team-wiki.yml"):
            self.assertTrue((target / path).exists(), path)
        skills = {p.name for p in (target / ".agents/skills").iterdir() if p.is_dir()}
        self.assertEqual(skills, {"team-knowledge", "team-lint", "team-pull", "team-task"})
        self.assertFalse((target / "tests").exists())
        templates = target / ".agents/skills/team-knowledge/templates"
        self.assertEqual({path.stem for path in templates.glob("*.md")}, {
            "Overview", "Resources", "Requirements", "Domain", "Design", "Research", "Guide",
        })
        self.assertFalse((target / "wiki-pages").exists())
        self.assertIn("--stage", (target / ".github/workflows/team-wiki.yml").read_text())
        self.assertFalse((target / "projects/team-wiki").exists())
        workflow = (target / ".github/workflows/team-wiki.yml").read_text(encoding="utf-8")
        self.assertNotIn(odd_name, workflow)
        self.assertFalse((target / "OWNED").exists())
        for action in ("lint", "graph"):
            run = subprocess.run([sys.executable, "-B", "engine/wiki.py", action], cwd=target,
                                 text=True, capture_output=True)
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)

    def test_existing_repo_and_index_are_preserved_and_idempotent(self):
        target = self.base / "existing"
        target.mkdir()
        subprocess.run(["git", "init", "-b", "develop"], cwd=target, check=True,
                       capture_output=True)
        (target / "README.md").write_text("user readme\n", encoding="utf-8")
        (target / "AGENTS.md").write_text("user rules\n", encoding="utf-8")
        subprocess.run(["git", "add", "."], cwd=target, check=True)
        subprocess.run(["git", "-c", "commit.gpgsign=false", "-c", "user.name=Test", "-c", "user.email=t@example.invalid",
                        "commit", "-m", "baseline"], cwd=target, check=True, capture_output=True)
        (target / "notes.txt").write_text("unrelated")
        subprocess.run(["git", "add", "notes.txt"], cwd=target, check=True)
        self.run_init(target, "--branch", "develop", "--apply")
        self.assertEqual((target / "README.md").read_text(encoding="utf-8"), "user readme\n")
        self.assertIn("user rules", (target / "AGENTS.md").read_text(encoding="utf-8"))
        branch = subprocess.check_output(["git", "branch", "--show-current"], cwd=target, text=True).strip()
        self.assertEqual(branch, "develop")
        status = subprocess.check_output(["git", "status", "--porcelain"], cwd=target, text=True)
        self.assertTrue(status.strip())
        self.assertEqual(subprocess.check_output(["git", "diff", "--cached", "--name-only"],
                                                 cwd=target, text=True).strip(), "notes.txt")
        before = self.snapshot(target)
        self.run_init(target, "--branch", "develop", "--apply")
        self.assertEqual(self.snapshot(target), before)
        self.assertEqual(subprocess.check_output(["git", "status", "--porcelain"],
                                                cwd=target, text=True), status)

    def test_generated_branch_graph_and_origin_guard(self):
        target = self.base / "repo"
        self.run_init(target, "--branch", "develop", "--name", "도서관", "--apply")
        def run(*args):
            return subprocess.check_output([sys.executable, "-B", *args], cwd=target, text=True)
        subprocess.run(["git", "remote", "add", "origin", "git@github.com:octo/alpha.git"],
                       cwd=target, check=True)
        (target / "ontology.json").write_text((ROOT / "tests/fixtures/booking/ontology.json").read_text())
        self.run_init(target, "--branch", "develop", "--name", "도서관", "--apply")
        self.assertIn("BookingRule", (target / "ontology.json").read_text())
        self.assertIn("도서관", run("viewer/build.py"))
        workflow = (target / ".github/workflows/team-wiki.yml").read_text()
        self.assertNotIn("--examples", workflow)
        self.assertEqual(workflow.count("vars.TEAM_WIKI_PAGES == 'true' && github.ref == 'refs/heads/develop'"), 3)
        self.assertNotIn("cryscham123", (target / ".agents/skills/team-pull/SKILL.md").read_text())
        for path in ("knowledge/K-001.json", "sources/S-001.md"):
            (target / path).write_bytes((ROOT / "tests/fixtures/booking" / path).read_bytes())
        pulls = json.loads((ROOT / "tests/fixtures/booking/pulls.json").read_text())
        pulls.append(dict(pulls[0], number=16, base={"ref": "develop"}))
        (target / "pulls.json").write_text(json.dumps(pulls))
        graph = run("engine/wiki.py", "graph", "--pulls", "pulls.json")
        self.assertIn("PR-16/mail", graph)
        self.assertNotIn("PR-8/mail", graph)
        subprocess.run(["git", "remote", "set-url", "origin", "git@github.com:octo/wrong.git"],
                       cwd=target, check=True)
        self.assertNotEqual(self.run_init(target, "--apply", ok=False).returncode, 0)

    def test_conflicts_fail_before_any_write(self):
        for kind in ("content", "symlink"):
            with self.subTest(kind=kind):
                target = self.base / kind
                target.mkdir()
                (target / "KEEP").write_text("untouched", encoding="utf-8")
                if kind == "content":
                    (target / "engine").mkdir()
                    (target / "engine/wiki.py").write_text("different\n", encoding="utf-8")
                else:
                    outside = self.base / "outside"
                    outside.mkdir(exist_ok=True)
                    (target / "engine").symlink_to(outside, target_is_directory=True)
                before = self.snapshot(target)
                result = self.run_init(target, "--apply", ok=False)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(self.snapshot(target), before)


if __name__ == "__main__":
    unittest.main()
