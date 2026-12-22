import json
import tempfile
import unittest
from pathlib import Path

from engine import wiki, wiki_home as home


class WikiHomeTests(unittest.TestCase):
    def test_repeat_and_change_preserve_manual_text(self):
        hand = "사람이 쓴 소개\r\n"
        once = home.managed(hand, "초안") + "끝 문단\r\n"
        self.assertEqual(home.managed(once, "초안"), once)
        self.assertEqual(home.managed(once, "수정"), once.replace("초안", "수정"))

    def test_damaged_blocks_stop_before_overwrite(self):
        for bad in [home.BEGIN, home.END, home.END + home.BEGIN, home.BEGIN * 2 + home.END]:
            with self.assertRaises(ValueError):
                home.managed(bad, "new")

    def test_links_are_scoped_and_skip_unadopted_decisions(self):
        pr = json.loads((wiki.DEMO / "pulls.json").read_text())[0]
        prs = [pr, dict(pr, number=9, merged_at=None), dict(pr, number=10, base={"ref": "other"})]
        text = home.render(wiki.DEMO, "octo/demo", prs, "https://octo.github.io/demo/")
        self.assertIn("https://github.com/octo/demo/pull/8", text)
        self.assertNotIn("/pull/9", text)
        self.assertNotIn("/pull/10", text)
        self.assertIn("sources/S-001.md", text)
        self.assertNotIn("sources/S-002.md", text)
        self.assertNotIn("## 원문", text)
        self.assertIn("https://octo.github.io/demo/", text)

    def test_empty_project_has_no_invented_docs_or_private_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("knowledge", "sources"):
                (root / name).mkdir()
            (root / "ontology.json").write_text('{"types":{},"relations":{}}')
            (root / "private.md").write_text("PRIVATE")
            (root / "team-wiki-name.txt").write_text("Title\n" + home.END)
            text = home.render(root, "octo/demo", [])
            for bad in (home.END, "PRIVATE", "### 채택한 결정", "### 프로젝트 지식"):
                self.assertNotIn(bad, text)
            self.assertIn("아직 등록된 지식이 없습니다", text)
