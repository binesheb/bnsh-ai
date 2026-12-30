"""Synthetic tests; no network, GitHub credentials or Windows device required."""
import importlib.util
import json
import tempfile
import unittest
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


if __name__ == "__main__":
    unittest.main()
