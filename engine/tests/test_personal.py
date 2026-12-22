import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from engine import wiki


class PersonalTests(unittest.TestCase):
    draft = "# 공개용\n\n## 원문\n가상 지침 5조\n\n## 출처 평가\n검증용 예시\n"
    secret = "개인 메모에만 존재하는 내용"

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "clone"
        self.data = Path(tmp.name) / "data"
        shutil.copytree(wiki.DEMO, self.root)
        self.git("init", "-q", "-b", "proposal/testing")
        self.git("remote", "add", "origin", "git@github.com:Example/One.git")
        self.note = self.data / "my_llm_wiki/example/one/P-001.md"
        self.target = self.root / "sources/S-003.md"
        self.run_cli("save", "P-001", body=self.secret)

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.root, check=True)

    def run_cli(self, *args, body="", ok=True):
        result = subprocess.run([sys.executable, "-B", str(wiki.ENGINE / "personal.py"), *args],
                                input=body, env=dict(os.environ, XDG_DATA_HOME=str(self.data)),
                                cwd=self.root, capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        return result.stdout if ok else result.stderr

    def prepare(self, text=None):
        self.run_cli("prepare", "P-001", "S-003", body=text or self.draft)
        preview = self.run_cli("preview", "P-001", "S-003")
        self.assertNotIn(self.secret, preview)
        return preview.split()[-1]

    def export(self, code, ok=False):
        return self.run_cli("export", "P-001", "S-003", "--reviewed", code, ok=ok)

    def test_separate_draft_and_no_overwrite(self):
        self.assertEqual(self.note.read_text(), self.secret)
        self.assertEqual(self.note.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.run_cli("list").strip(), "P-001")
        self.assertFalse(self.target.exists())
        self.export(self.prepare(), ok=True)
        self.assertEqual(self.target.read_text(), self.draft)
        self.run_cli("save", "P-001", body="changed", ok=False)
        self.assertEqual(self.note.read_text(), self.secret)
        self.assertNotIn(self.secret, "".join(f.read_text() for f in self.root.rglob("*.md")))

    def test_scope_by_repo(self):
        self.git("remote", "set-url", "origin", "https://github.com/example/one.git")
        self.assertEqual(self.run_cli("show", "P-001").strip(), self.secret)
        self.git("remote", "set-url", "origin", "https://github.com/example/two.git")
        self.assertEqual(self.run_cli("list"), "")
        self.run_cli("show", "P-001", ok=False)

    def test_changed_text_and_existing_file(self):
        code = self.prepare()
        draft = self.note.with_name("P-001_S-003.md")
        draft.write_text(self.draft + "추가 문장")
        self.assertIn("재확인", self.export(code))
        self.assertFalse(self.target.exists())
        draft.write_text(self.draft)
        self.target.write_text("기존 문서")
        self.export(code)
        self.assertEqual(self.target.read_text(), "기존 문서")

    def test_wrong_format_and_path(self):
        self.run_cli("save", "../P-002", body="x", ok=False)
        self.run_cli("prepare", "P-001", "../S-003", body="x", ok=False)
        self.assertIn("출처 평가", self.export(self.prepare("# 예시\n## 원문\nx")))
        self.assertFalse(self.target.exists())

    def test_main_and_symlink(self):
        code = self.prepare()
        self.git("branch", "-m", "main")
        self.assertIn("제안 브랜치", self.export(code))
        self.git("branch", "-m", "proposal/second")
        self.note.with_name("P-001_S-003.md").unlink()
        self.note.with_name("P-001_S-003.md").symlink_to(self.note)
        self.export(code)
        self.assertFalse(self.target.exists())

    def test_reject_data_home_inside_repo(self):
        self.data = self.root / "data"
        self.run_cli("save", "P-002", body=self.secret, ok=False)
        self.assertFalse(self.data.exists())

    def test_json_proposal(self):
        import json
        entity = json.loads((wiki.DEMO / "knowledge/K-001.json").read_text())
        entity["id"] = "K-002"
        self.run_cli("prepare", "P-001", "K-002", body=json.dumps(entity))
        stamp = self.run_cli("preview", "P-001", "K-002").split()[-1]
        self.run_cli("export", "P-001", "K-002", "--reviewed", stamp)
        self.assertEqual(json.loads((self.root / "knowledge/K-002.json").read_text()), entity)
        self.assertFalse((self.root / "knowledge/K-002.md").exists())
