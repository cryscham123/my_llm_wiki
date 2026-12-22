"""The wrapper tests never create repositories or mutate GitHub."""

import importlib.util
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "team_init.py"
SPEC = importlib.util.spec_from_file_location("team_init_cli", SOURCE)
assert SPEC and SPEC.loader
cli = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(cli)


class InitCliTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.target = Path(self.temporary.name) / "project"

    def test_default_is_script_preview_without_writes(self):
        with patch.object(cli, "command") as run:
            cli.main([str(self.target), "--repo", "octo/alpha"])
        self.assertFalse(self.target.exists())
        argv = run.call_args.args[0]
        self.assertEqual(Path(argv[2]), cli.INIT)
        self.assertNotIn("--apply", argv)

    def test_local_apply_forwards_options_and_validates(self):
        with patch.object(cli, "command"), patch.object(cli, "validate") as validate:
            cli.main([str(self.target), "--repo", "octo/alpha", "--branch", "develop",
                      "--name", "Alpha", "--apply"])
        validate.assert_called_once_with(self.target.absolute())

    def test_read_only_projects_scope_stops_before_creating_repo(self):
        with patch.object(cli, "command") as run:
            run.return_value.stdout = "X-Oauth-Scopes: repo, read:project\r\n\r\nocto\n"
            with self.assertRaisesRegex(ValueError, "project 쓰기 권한"):
                cli.main([str(self.target), "--repo", "octo/alpha", "--create", "public", "--apply"])
            self.assertEqual(run.call_count, 1)
            self.assertFalse(self.target.exists())

    def test_explicit_new_public_create(self):
        files = ".github/workflows/team-wiki.yml\0engine/wiki_home.py\0"
        with patch.object(cli, "command") as run, patch.object(cli, "validate"), \
                patch.object(cli, "git_output", return_value=files):
            run.return_value.stdout = "X-Oauth-Scopes: repo, project\r\n\r\nocto\n"
            with patch.object(cli, "remote_workflow_ready"):
                cli.main([str(self.target), "--repo", "octo/alpha", "--create", "public", "--apply"])
        calls = [c.args[0] for c in run.call_args_list]
        self.assertIn(["gh", "repo", "create", "octo/alpha", "--public", "--source",
                       self.target, "--remote", "origin", "--push"], calls)
        self.assertEqual(calls[-1][3:], ["octo/alpha", "--collaboration", "--apply"])

    def test_create_refuses_an_existing_target_before_commands(self):
        self.target.mkdir()
        (self.target / "keep.txt").write_text("keep", encoding="utf-8")
        with patch.object(cli, "command") as run, self.assertRaises(ValueError):
            cli.main([str(self.target), "--repo", "octo/alpha", "--create", "private",
                      "--apply"])
        run.assert_not_called()

    def test_github_apply_checks_workflow_and_forwards_setup_flags(self):
        (self.target / ".git").mkdir(parents=True)
        responses = [
            subprocess.CompletedProcess([], 0, stdout="git@github.com:octo/alpha.git\n", stderr=""),
            subprocess.CompletedProcess([], 0, stdout="staged", stderr=""),
            subprocess.CompletedProcess([], 0, stdout="", stderr=""),  # init.py
            subprocess.CompletedProcess([], 0, stdout="staged", stderr=""),
            subprocess.CompletedProcess([], 0, stdout="main\n", stderr=""),
            subprocess.CompletedProcess([], 0, stdout="", stderr=""),
            subprocess.CompletedProcess([], 0, stdout="", stderr=""),  # setup_github.py
        ]
        with patch.object(cli, "command", side_effect=responses) as run, \
                patch.object(cli, "validate"):
            cli.main([str(self.target), "--repo", "octo/alpha", "--github", "--apply",
                      "--no-publish"])
        setup_argv = run.call_args.args[0]
        self.assertEqual(Path(setup_argv[2]), cli.SETUP)
        self.assertEqual(setup_argv[3:], ["octo/alpha", "--collaboration", "--apply",
                                         "--no-publish"])
        self.assertTrue(any("contents/.github/workflows/team-wiki.yml?ref=main" in repr(item)
                            for item in run.call_args_list))


if __name__ == "__main__":
    unittest.main()
