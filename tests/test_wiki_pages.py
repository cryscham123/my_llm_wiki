import io
import json
from contextlib import redirect_stdout
import shutil
import tempfile
import unittest
from pathlib import Path

from engine import wiki, wiki_home as home


class PageTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "root"
        shutil.copytree(wiki.DEMO, self.root)
        self.pages = self.root / "wiki-pages"
        self.pages.mkdir()
        self.file = self.pages / "Design.md"
        self.file.write_text("# 예약 흐름\n\n언제 확정할까?\n\n## 승인 | K-001\n\n{{K-001}}")
        self.out = Path(tmp.name) / "out"
        self.out.mkdir()

    def build(self):
        return home.pages(self.root, "octo/alpha", [])

    def test_linked_pages_and_current_scope(self):
        pages = self.build()
        self.assertIn("https://github.com/octo/alpha/wiki/Team-Design", pages["Home"])
        self.assertNotIn("{{", pages["Team-Design"])
        self.assertIn("sources/S-001.md", pages["Team-Design"])
        record = self.root / "knowledge/K-001.json"
        obj = json.loads(record.read_text())
        obj["scope"] = "새로운 조건"
        record.write_text(json.dumps(obj))
        self.assertIn(obj["scope"], self.build()["Team-Design"])

    def test_all_six_templates_and_multiple_design_pages(self):
        for name in ("Overview", "Requirements", "Domain", "Research", "Guide", "Design-score"):
            shutil.copyfile(self.file, self.pages / (name + ".md"))
        self.assertEqual(len(self.build()), 8)

    def test_invalid_page_or_unknown_evidence_stops(self):
        for bad in ("# 질문\n본문", "## 조건 | K-999\n설명", "## 조건 | K-001\n{{K-002}}",
                    "## 조건 | K-001\n<!-- 빈 항목 -->", "## 조건 | K-001\n" + home.END):
            self.file.write_text("# 이름\n\n안내\n\n" + bad)
            with self.assertRaises(ValueError):
                self.build()

    def test_user_text_survives_rebuild_and_retirement(self):
        path = self.out / "Team-Design.md"
        path.write_bytes("소개\r\n".encode())
        home.publish(self.out, self.build())
        before = path.read_bytes() + b"manual\r\n"
        path.write_bytes(before)
        home.publish(self.out, self.build())
        self.assertEqual(path.read_bytes(), before)
        self.file.unlink()
        pages = self.build()
        self.assertEqual(list(pages), ["Home"])
        home.publish(self.out, pages)
        self.assertIn("소개\r\n".encode(), path.read_bytes())
        self.assertTrue(path.read_bytes().endswith(b"manual\r\n"))
        self.assertNotIn("## 승인", path.read_text())

    def test_broken_link_and_review_when_source_changes(self):
        out = io.StringIO()
        with redirect_stdout(out):
            home.pages(self.root, "octo/alpha", [], changed={"S-001"})
        self.assertIn("wiki-pages/Design.md", out.getvalue())
        self.file.write_text(self.file.read_text() + "\n[미작성](Team-Guide)")
        with self.assertRaisesRegex(ValueError, "Team-Guide"):
            self.build()

    def test_failure_before_any_write(self):
        p = self.out / "Team-Design.md"
        p.write_text(home.BEGIN)
        with self.assertRaises(ValueError):
            home.publish(self.out, self.build())
        self.assertFalse((self.out / "Home.md").exists())
        p.unlink()
        p.symlink_to(self.file)
        with self.assertRaises(ValueError):
            home.publish(self.out, self.build())
        self.assertFalse((self.out / "Home.md").exists())

    def test_unrelated_files_and_invalid_names(self):
        manual = self.out / "Team-Other.md"
        manual.write_text("untouched")
        home.publish(self.out, self.build())
        self.assertEqual(manual.read_text(), "untouched")
        self.file.rename(self.pages / "Unknown.md")
        with self.assertRaises(ValueError):
            self.build()
