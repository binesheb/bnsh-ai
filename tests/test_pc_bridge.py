"""Synthetic tests; no network, GitHub credentials or Windows device required."""
import importlib.util
import json
import tempfile
import unittest
import subprocess
from unittest.mock import patch
from pathlib import Path

spec = importlib.util.spec_from_file_location("pc_bridge", Path(__file__).parents[1] / "tools" / "pc_bridge.py")
bridge = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bridge)

JOB = {"schema": bridge.SCHEMA, "job_id": "a" * 32, "operation": "ping"}
TOKEN = bridge.decision_token(JOB)


def issue(job=JOB, author=bridge.OWNER_ID, state="open"):
    return {"user": {"id": author}, "state": state, "body": json.dumps(job)}


def comment(body, author=bridge.OWNER_ID, id=1):
    return {"user": {"id": author}, "body": body, "id": id}


class FakeGitHub:
    def __init__(self, comments=(), *, identity=bridge.OWNER_ID, second=None):
        self.comments = list(comments)
        self.identity = identity
        self.second = second
        self.calls = 0
        self.posts = []

    def api(self, method, endpoint):
        assert (method, endpoint) == ("GET", "user")
        return {"id": self.identity}

    def snapshot(self, number):
        self.calls += 1
        if self.calls > 1 and self.second is not None:
            return self.second
        return issue(), self.comments

    def post(self, number, body):
        self.posts.append(body)
        self.comments.append(comment(body, id=2))


class PairingTests(unittest.TestCase):
    def test_unapproved_and_non_owner(self):
        for comments in ([], [comment("APPROVE " + TOKEN, author=999)]):
            self.assertEqual(bridge.choose(issue(), comments)[1], "pending")

    def test_exact_approval(self):
        self.assertEqual(bridge.choose(issue(), [comment("APPROVE " + TOKEN)])[1], "approve")

    def test_reject_and_hold_supersede(self):
        for action in ("REJECT", "HOLD"):
            comments = [comment(action + " " + TOKEN, id=2), comment("APPROVE " + TOKEN)]
            self.assertEqual(bridge.choose(issue(), comments)[1], action.lower())

    def test_request_mutation_invalidates_approval(self):
        changed = {**JOB, "operation": "check-docs"}
        self.assertEqual(bridge.choose(issue(changed), [comment("APPROVE " + TOKEN)])[1], "pending")

    def test_unsupported_input_denied(self):
        cases = [{**JOB, "operation": "powershell"}, {**JOB, "command": "anything"},
                 {**JOB, "job_id": "../../secret"}, {**JOB, "operation": []}]
        for job in cases:
            self.assertIsNone(bridge.parse_job(issue(job)))
        self.assertIsNone(bridge.parse_job(issue(author=999)))
        self.assertIsNone(bridge.parse_job(issue(state="closed")))

    def test_wrong_authenticated_account(self):
        with self.assertRaises(PermissionError):
            bridge.poll(FakeGitHub(identity=999), 1, Path("."))

    def test_approval_rechecked_before_action(self):
        client = FakeGitHub([comment("APPROVE " + TOKEN)],
                            second=(issue(), [comment("HOLD " + TOKEN)]))
        self.assertEqual(bridge.poll(client, 1, Path(".")), "changed")
        self.assertFalse(client.posts)

    def test_round_trip_and_idempotence(self):
        client = FakeGitHub([comment("APPROVE " + TOKEN)])
        self.assertEqual(bridge.poll(client, 1, Path(".")), "reported")
        self.assertIn("PASS: outbound pairing round trip", client.posts[0])
        self.assertEqual(bridge.poll(client, 1, Path(".")), "completed")
        self.assertEqual(len(client.posts), 1)

    def test_docs_check_never_reads_contents(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            job = {**JOB, "operation": "check-docs"}
            self.assertIn("FAIL", bridge.execute(job, path))
            (path / "docs").mkdir()
            for name in ("PRD.md", "IMPLEMENTATION-ROADMAP.md"):
                (path / "docs" / name).write_text("SENSITIVE TEST DATA")
            result = bridge.execute(job, path)
            self.assertIn("PASS", result)
            self.assertNotIn("SENSITIVE", result)


class TestRepoPOC(unittest.TestCase):
    job = {**JOB, "operation": "test-repo", "commit": bridge.TEST_COMMIT}

    def test_pinned_commit_only(self):
        self.assertEqual(bridge.parse_job(issue(self.job)), self.job)
        for changed in ({**self.job, "commit": "0" * 40},
                        {**self.job, "repo": "another/repo"},
                        {**self.job, "command": "anything"},
                        {**self.job, "commit": "--help"}):
            self.assertIsNone(bridge.parse_job(issue(changed)))
        self.assertIsNone(bridge.parse_job(issue({**JOB, "operation": "test-repo"})))

    def test_decision_gate_and_report(self):
        token = bridge.decision_token(self.job)
        with patch.object(bridge, "run_repo_tests", return_value="PASS: bounded test evidence") as run:
            for comments in ([], [comment("APPROVE " + token, author=999)],
                             [comment("APPROVE " + token), comment("HOLD " + token, id=2)]):
                client = FakeGitHub(comments)
                with patch.object(client, "snapshot", return_value=(issue(self.job), comments)):
                    self.assertNotEqual(bridge.poll(client, 1, Path("."), allow_test=True), "reported")
            run.assert_not_called()
            comments = [comment("APPROVE " + token)]
            client = FakeGitHub(comments)
            with patch.object(client, "snapshot", return_value=(issue(self.job), comments)):
                self.assertEqual(bridge.poll(client, 1, Path(".")), "test-mode-required")
                run.assert_not_called()
                self.assertEqual(bridge.poll(client, 1, Path("."), allow_test=True), "reported")
            self.assertEqual(client.posts, [bridge.result_prefix(self.job) + "\nPASS: bounded test evidence"])
            run.assert_called_once_with(self.job)

    def test_fixed_pipeline_and_bounded_output(self):
        calls = []
        roots = []
        def fake_run(argv, cwd, env, timeout, capture=False):
            calls.append(argv)
            roots.append(Path(env["HOME"]).parent)
            self.assertNotIn("GH_TOKEN", env)
            self.assertNotIn("GITHUB_TOKEN", env)
            if "rev-parse" in argv:
                return subprocess.CompletedProcess(argv, 0, stdout=bridge.TEST_COMMIT.encode())
            if "pytest" in argv:
                report = Path(next(a.split("=", 1)[1] for a in argv if a.startswith("--junitxml=")))
                report.write_text('<testsuites><testsuite tests="3" failures="0" errors="0" skipped="1">'
                                  '<testcase name="private filename"/></testsuite></testsuites>')
            return subprocess.CompletedProcess(argv, 0)
        with patch.object(bridge.shutil, "which", return_value="git"), patch.object(bridge, "_run", side_effect=fake_run):
            result = bridge.run_repo_tests(self.job)
        self.assertTrue(result.startswith("PASS:"))
        self.assertIn("passed=2 failed=0 errors=0 skipped=1", result)
        self.assertNotIn("private filename", result)
        self.assertTrue(any(bridge.TEST_URL in argv and bridge.TEST_COMMIT in argv for argv in calls))
        self.assertEqual(len(calls), 7)
        self.assertFalse(roots[0].exists())

    def test_wrong_checkout_prevents_tests(self):
        with patch.object(bridge.shutil, "which", return_value="git"), patch.object(bridge, "_run") as run:
            run.side_effect = [subprocess.CompletedProcess([], 0)] * 3 + [
                subprocess.CompletedProcess([], 0, stdout=b"wrong")]
            result = bridge.run_repo_tests(self.job)
        self.assertIn("stage=verify-commit", result)
        self.assertEqual(run.call_count, 4)

    def test_timeout_reports_stage(self):
        with patch.object(bridge.shutil, "which", return_value="git"), patch.object(
            bridge, "_run", side_effect=subprocess.TimeoutExpired("git", 30)
        ):
            result = bridge.run_repo_tests(self.job)
        self.assertIn("stage=git-init timeout", result)


if __name__ == "__main__":
    unittest.main()

