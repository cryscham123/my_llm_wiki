"""Exercise the read-only CLI recipe using two simulated GitHub identities."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / ".agents/skills/team-pull/scripts/pull.sh"


@unittest.skipUnless(shutil.which("jq") and shutil.which("sh"), "CLI fixture requires jq and sh")
class PullTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        # Apply the actual --jq filters. Reject any unexpected request or write.
        cli = self.root / "gh"
        cli.write_text("""#!/bin/sh
set -eu
test "$1" = api
shift
if [ "$1" = --paginate ]; then paged=1; shift; fi
test "$#" = 3 && test "$2" = --jq || exit 64
case "$1" in
  user) echo "{\\"login\\":\\"$LOGIN\\"}" | jq -r "$3" ;;
  repos/team/wiki/commits/main) echo '{"sha":"abcd"}' | jq -r "$3" ;;
  repos/team/wiki/pulls\\?state=open\\&per_page=100) test "$paged" = 1; jq -c "$3" pulls ;;
  repos/team/wiki/milestones\\?state=open\\&per_page=100) test "$paged" = 1; jq -c "$3" milestones ;;
  repos/team/wiki/issues\\?state=open\\&per_page=100) test "$paged" = 1; jq -c "$3" issues ;;
  *) exit 64 ;;
esac
""")
        cli.chmod(0o700)
        (self.root / "milestones").write_text("[]")
        self.pr = {"number": 18, "user": {"login": "alice"}, "head": {"sha": "1111"},
                   "requested_reviewers": [{"login": "bob"}], "requested_teams": []}
        (self.root / "issues").write_text(json.dumps([
            {"number": 18, "pull_request": {}},
            {"number": 12, "assignees": [{"login": "bob"}]}]))

    def pull(self, login, repo="team/wiki"):
        (self.root / "pulls").write_text(json.dumps([self.pr]))
        return subprocess.run(["sh", str(SCRIPT), repo], cwd=self.root, text=True,
                              capture_output=True,
                              env=dict(os.environ, LOGIN=login, PATH=f"{self.root}:{os.environ['PATH']}"))

    def test_request_reply_and_rerequest(self):
        def rows(login):
            result = self.pull(login)
            self.assertEqual(result.returncode, 0, result.stderr)
            return [json.loads(line) for line in result.stdout.splitlines() if line.startswith("{")]
        self.assertEqual(rows("alice")[0]["group"], "mine")
        pr, issue = rows("bob")
        self.assertEqual((pr["group"], pr["head"], issue["issue"]), ("review", "1111", 12))
        self.pr["requested_reviewers"] = []
        self.assertEqual(rows("bob")[0]["group"], "open")
        self.pr.update(head={"sha": "2222"}, requested_reviewers=[{"login": "bob"}])
        self.assertEqual(rows("bob")[0]["head"], "2222")
        self.assertEqual(rows("bob")[0]["group"], "review")

    def test_goal_without_tasks_and_unassigned_task(self):
        (self.root / "milestones").write_text('[{"number":4,"title":"검증"}]')
        (self.root / "issues").write_text('[{"number":8,"assignees":[],"milestone":null},'
                                          '{"number":9,"assignees":[],"milestone":{"number":6,"state":"closed"}}]')
        result = self.pull("bob")
        self.assertEqual(result.returncode, 0, result.stderr)
        rows = [json.loads(line) for line in result.stdout.splitlines() if line.startswith("{")]
        self.assertEqual(rows[1]["objective"], 4)
        self.assertIsNone(rows[2]["milestone"])
        self.assertEqual(rows[3]["milestone"]["state"], "closed")
        (self.root / "milestones").unlink()
        self.assertNotEqual(self.pull("bob").returncode, 0)

    def test_partial_read_or_bad_repository_is_not_success(self):
        (self.root / "issues").unlink()
        self.assertNotEqual(self.pull("bob").returncode, 0)
        self.assertEqual(self.pull("bob", "team/wiki/other").returncode, 2)
