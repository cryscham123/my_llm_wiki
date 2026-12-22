import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from engine import github_links as gh, wiki
from viewer import build


class ObjectiveTests(unittest.TestCase):
    def setUp(self):
        self.goal = dict(number=7, title="예약 승인", state="open", due_on="2027-02-01T00:00:00Z",
                         description="## 배경\nS-002\n## 성공 기준\n승인 후 발송\n## 근거\nPR-8/mail\n## 달성 결과\nK-002")
        self.task = dict(number=7, state="open", milestone=self.goal, body="## 완료 기준\n발송 확인")
        self.issues = [self.task, dict(self.task, number=8, state="closed"),
                       dict(number=9, state="open", blocked_by=[7], body="## 근거\nS-002"),
                       dict(self.task, number=10, pull_request={})]
        self.pulls = json.loads((wiki.DEMO / "pulls.json").read_text())
        self.graph = wiki.load(wiki.DEMO)
        gh.attach(self.graph, wiki.DEMO, self.pulls, self.issues)

    def test_objective_evidence_reaches_tasks_and_downstream(self):
        self.assertEqual(self.graph["M-7"], {"PR-8/mail"})
        out = io.StringIO()
        with redirect_stdout(out):
            wiki.report(self.graph, ["K-001.needsApproval"], self.issues)
        self.assertIn("검토 후보 #7 · 근거 M-7", out.getvalue())
        self.assertIn("검토 후보 #9 · 선행 업무 #7", out.getvalue())
        self.assertNotIn("#8", out.getvalue())
        self.assertNotIn("#10", out.getvalue())
        self.assertNotIn("연결 확인 필요 #7", out.getvalue())

    def test_usage_counts_one_task_even_with_two_paths(self):
        self.task["body"] = "## 근거\nPR-8/mail"
        out = io.StringIO()
        with redirect_stdout(out):
            wiki.usage(self.graph, ["PR-8/mail"], self.issues, self.pulls)
        self.assertIn("인용 업무 2건 #7 #8", out.getvalue())

    def test_graph_direction_and_closed_boundary(self):
        group = build.snapshot(wiki.DEMO, "예약", self.issues, self.pulls)
        self.assertEqual([n["title"] for n in group["nodes"] if n["kind"] == "objective"], ["예약 승인"])
        self.assertIn(["PR-8/mail", "M-7", "목표 근거"], group["links"])
        self.assertIn(["M-7", "#7", "목표에 속한 업무"], group["links"])
        self.assertEqual(wiki.impact({k: set(v) for k, v in group["dependencies"].items()}, ["M-7"]),
                         {"M-7", "#7", "#9"})
        self.assertNotIn("#10", group["dependencies"])
        out = io.StringIO()
        with redirect_stdout(out):
            wiki.render(self.graph, [], self.issues)
        self.assertIn("목표에 속한 업무| T7", out.getvalue())

    def test_conflicting_copies_of_one_milestone_require_refresh(self):
        issues = [self.task, dict(self.task, number=11, milestone=dict(self.goal, title="다른 버전"))]
        with self.assertRaisesRegex(ValueError, "M-7"):
            gh.attach(wiki.load(wiki.DEMO), wiki.DEMO, self.pulls, issues)

    @patch("engine.github_links.subprocess.check_output")
    def test_github_reads_native_milestone_and_unassigned_task(self, mock):
        mock.side_effect = [json.dumps([dict(self.task, issue_dependencies_summary={"blocked_by": 0}),
                                       dict(self.task, number=2, milestone=None,
                                            issue_dependencies_summary={"blocked_by": 0})]), "[]"]
        tasks, _ = gh.github("team/wiki")
        self.assertEqual(tasks[0]["milestone"]["description"], self.goal["description"])
        self.assertEqual(gh.task_refs(tasks[1]), set())
