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
            has_wiki=True, has_pages=False, has_discussions=False, has_issues=True)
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
                       SITE, {"state": "active"}, {}, {}, self.links({"url": "board"}))
        setup.setup(REPO, True, True, True)
        self.assertEqual(self.gh.call_count, 6)
        self.assertNotIn("TEAM_WIKI_PAGES", repr(self.gh.call_args_list))
        self.assertIn("TEAM_WIKI_SYNC", repr(self.gh.call_args_list))
        self.assertNotIn("project', 'create", repr(self.gh.call_args_list))

    def test_link_create_and_status_kanban(self):
        new = dict(id="board-5", number=5, url="link")
        empty = dict(closed=False, items={"totalCount": 0}, field={"id": "status-5", "options": []},
                     views={"nodes": [], "pageInfo": {"hasNextPage": False}})
        options = [{"name": n} for n in ("AI Suggest", "Backlog", "Ready", "In Progress", "Blocked", "Done")]
        view = dict(layout="BOARD_LAYOUT", number=3, verticalGroupByFields={"nodes": [{"id": "status-5"}]})
        ready = dict(empty, field=dict(id="status-5", options=options),
                     views=dict(pageInfo={"hasNextPage": False}, nodes=[view]))
        self.responses(dict(META, owner={"node_id": "owner"}, node_id="repo"), self.links(),
                       {"totalCount": 0, "projects": []}, {"data": {"createProjectV2": {"projectV2": new}}},
                       self.links(new), {"data": {"node": empty}}, {"data": {}}, {"data": {}},
                       {"data": {"node": ready}}, dict(META, has_discussions=True))
        setup.setup(REPO, True, collaboration=True, no_publish=True)
        calls = self.gh.call_args_list
        self.assertEqual(calls[3].kwargs["payload"]["variables"]["repo"], "repo")
        mutation = calls[6].kwargs["payload"]["variables"]
        self.assertEqual(mutation["field"], "status-5")
        self.assertEqual([o["name"] for o in mutation["options"]], [o["name"] for o in options])
        self.assertIn("BOARD_LAYOUT", calls[7].kwargs["payload"]["query"])
        self.assertIn("has_discussions=true", calls[-1].args)

    def test_existing_status_ids_and_custom_options(self):
        previous = [dict(name=n, id=str(i)) for i, n in enumerate(list(setup.STATES)[1:])]
        saved = setup.status_options(previous)
        self.assertEqual(saved[1:], previous)
        self.assertEqual(saved[0]["name"], "AI Suggest")
        self.assertEqual(setup.status_options(saved), saved)
        with self.assertRaisesRegex(ValueError, "사용자 지정"):
            setup.status_options([{"name": "Local"}])

    def test_partial_setup_does_not_duplicate_a_board(self):
        self.responses(META, self.links(), {"totalCount": 1, "projects": [{"title": "alpha · Team Wiki"}]})
        with self.assertRaises(ValueError):
            setup.setup(REPO, True, collaboration=True, no_publish=True)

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

    def test_public_collaboration_includes_pages_and_wiki(self):
        self.responses(dict(META, has_wiki=False, has_discussions=True), {"state": "active"},
                       {}, SITE, {}, {}, {}, {}, self.links({"url": "board"}))
        setup.setup(REPO, True, collaboration=True)
        log = repr(self.gh.call_args_list)
        for field in ("TEAM_WIKI_PAGES", "has_wiki=true", "TEAM_WIKI_SYNC", "ref=develop"):
            self.assertIn(field, log)

    def test_private_and_opt_out_never_enable_publishing(self):
        for private in (True, False):
            self.responses(dict(META, has_discussions=True, private=private), self.links({"url": "board"}))
            setup.setup(REPO, True, collaboration=True, no_publish=not private)
            self.assertNotIn("TEAM_WIKI_", repr(self.gh.call_args_list))
