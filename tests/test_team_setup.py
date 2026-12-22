"""No real GitHub state is changed in these tests."""
import importlib.util
import json
import unittest
from pathlib import Path
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[1] / ".agents/skills/team-init/scripts/setup_github.py"
spec = importlib.util.spec_from_file_location("setup_github", SOURCE)
assert spec and spec.loader
setup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(setup)

REPO = "octo/alpha"
META = dict(full_name=REPO, visibility="public", private=False, default_branch="develop",
            has_pages=False, has_discussions=False, has_issues=True)
SITE = dict(html_url="https://custom.example.org/", build_type="workflow", cname="custom.example.org")


class SetupTests(unittest.TestCase):
    def setUp(self):
        self.gh = self.enter_patch(patch.object(setup, "gh"))
        self.enter_patch(patch("builtins.print"))

    def enter_patch(self, context):
        self.addCleanup(context.stop)
        return context.start()

    def responses(self, *items):
        self.gh.side_effect = [json.dumps(item) for item in items]

    @staticmethod
    def links(*nodes):
        return {"data": {"repository": {"projectsV2": {
            "nodes": list(nodes), "pageInfo": {"hasNextPage": False}}}}}

    def test_preview_does_not_mutate(self):
        self.responses(META, self.links())
        setup.setup(REPO, collaboration=True, pages=True)
        self.assertEqual(self.gh.call_count, 2)
        for call in self.gh.call_args_list:
            self.assertNotIn("-X", call.args)

    def test_existing_board_and_pages_are_preserved(self):
        self.responses(dict(META, has_pages=True, has_discussions=True),
                       self.links({"url": "board"}), SITE)
        setup.setup(REPO, True, True, True)
        self.assertEqual(self.gh.call_count, 3)
        for call in self.gh.call_args_list:
            self.assertNotIn("-X", call.args)

    def test_only_new_board_status_is_configured(self):
        new = dict(id="board-5", number=5, url="link")
        options = [{"name": n} for n in ("Backlog", "Ready", "In Progress", "Blocked", "Done")]
        self.responses(META, self.links(), {"totalCount": 0, "projects": []}, new,
                       {"fields": [{"name": "Status", "id": "status-5"}]},
                       {"data": {"updateProjectV2Field": {"projectV2Field": {"options": options}}}},
                       {}, self.links(new), dict(META, has_discussions=True))
        setup.setup(REPO, True, collaboration=True)
        calls = self.gh.call_args_list
        mutation = calls[5].kwargs["payload"]["variables"]
        self.assertEqual(mutation["field"], "status-5")
        self.assertEqual([o["name"] for o in mutation["options"]], [o["name"] for o in options])
        self.assertEqual(calls[6].args, ("project", "link", "5", "--owner", "octo", "--repo", REPO))
        self.assertIn("has_discussions=true", calls[-1].args)

    def test_partial_setup_does_not_duplicate_a_board(self):
        self.responses(META, self.links(), {"totalCount": 1, "projects": [{"title": "alpha · Team Wiki"}]})
        with self.assertRaises(ValueError):
            setup.setup(REPO, True, collaboration=True)

    def test_pages_dispatch_uses_real_branch_and_no_domain_override(self):
        self.responses(META, {"state": "active"}, {}, SITE, {}, {})
        setup.setup(REPO, True, pages=True)
        calls = self.gh.call_args_list
        self.assertIn("build_type=workflow", calls[2].args)
        self.assertIn("TEAM_WIKI_PAGES", calls[4].args)
        self.assertIn("ref=develop", calls[5].args)
        self.assertNotIn("cname=", repr(calls))

    def test_private_repo_is_not_published(self):
        self.responses(dict(META, private=True))
        with self.assertRaises(ValueError):
            setup.setup(REPO, True, pages=True)
        self.assertEqual(self.gh.call_count, 1)
