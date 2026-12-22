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
        self.file.write_text(self.document("Design"))
        self.out = Path(tmp.name) / "out"
        self.out.mkdir()

    def document(self, kind):
        source = (home.TEMPLATE_DIR / (kind + ".md")).read_text()
        parts = ["# 예약 설계서", "예약 처리와 승인 조건"]
        for header in source.splitlines():
            if header.startswith("## "):
                parts.extend([header.replace("K-번호", "K-001"), "예약 처리"])
        if kind == "Resources":
            parts[3] = parts[5] = "미확인"
        parts.append("{{K-001}}")
        return "\n\n".join(parts)

    def test_ordered_template_and_evidence_index(self):
        page = self.build()["Team-Design"]
        fields = [line.split("**")[1] for line in page.splitlines() if line.startswith("| **")]
        self.assertEqual(fields, ["목적", "입력", "처리", "출력", "제약", "미결 사항"])
        self.assertIn("## 1. 미결 사항", page)
        self.assertIn("항목별 근거", page)
        source = self.file.read_text()
        for old, new in [("## 입력", "## 출력"), ("## 입력", "## 입력값"),
                         ("예약 설계서", "어떻게 예약할까?"), ("예약 처리\n\n## 입력", "  \n\n## 입력")]:
            self.file.write_text(source.replace(old, new))
            with self.assertRaises(ValueError):
                self.build()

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

    def test_all_seven_templates_and_multiple_design_pages(self):
        for name in ("Overview", "Resources", "Requirements", "Domain", "Research", "Guide", "Design-score"):
            (self.pages / (name + ".md")).write_text(self.document(name.split("-")[0]))
        result = self.build()
        self.assertEqual(len(result), 9)
        for slug, page in result.items():
            if slug != "Home":
                self.assertEqual(page.count("| **"), 6, slug)
        self.assertEqual(result["Team-Design"], result["Team-Design-score"])

    def test_resource_inventory(self):
        source = self.document("Resources").replace("예약 설계서", "보유 자원")
        for field, columns, values in [
            ("하드웨어", "장비명 | 모델·사양 | 수량 | 용도 | 사용 상태", "실험용 PC | 16 GB | 2대 | 계산 | 예약 가능"),
            ("소프트웨어", "제품명 | 버전 | 라이선스 | 사용 가능 인원 | 용도", "도구 | 1.0 | 교육용 | 3명 | 분석"),
        ]:
            header = f"## {field} | K-001"
            source = source.replace(header + "\n\n미확인",
                                    f"{header}\n\n공용 | 실습\n\n| {columns} |\n| --- | --- | --- | --- | --- |\n| {values} |")
        path = self.pages / "Resources.md"
        path.write_text(source)
        page = self.build()["Team-Resources"]
        self.assertIn(r"| **하드웨어** | 공용 \| 실습 |", page)
        self.assertIn("## 2. 소프트웨어", page)
        self.assertIn("교육용 | 3명", page)
        self.assertIn("/wiki/Team-Resources", self.build()["Home"])
        for old, new in [("제품명 | 버전", "버전 | 제품명"), ("3명", " "), ("16 GB | ", "")]:
            path.write_text(source.replace(old, new))
            with self.assertRaisesRegex(ValueError, "목록 양식"):
                self.build()

    def test_invalid_page_or_unknown_evidence_stops(self):
        for bad in ("# 질문\n본문", "## 조건 | K-999\n설명", "## 조건 | K-001\n{{K-002}}",
                    "## 조건 | K-001\n<!-- 빈 항목 -->", "## 조건 | K-001\n" + home.END):
            self.file.write_text(self.document("Design").replace("## 미결 사항 | K-001\n\n예약 처리\n\n{{K-001}}", bad.replace("## 조건", "## 미결 사항")))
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
        self.assertNotIn("## 1. 미결 사항", path.read_text())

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
