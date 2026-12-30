"""Outbound, approval-gated BNSH PC pairing pilot; no remote shell or file uploads."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = "binesheb/bnsh-ai"
OWNER_ID = 31845423
SCHEMA = "bnsh-pc-v1"
OPERATIONS = {"ping", "check-docs"}
JOB_ID = re.compile(r"[0-9a-f]{32}")


def authorized_author(obj):
    return (obj.get("user") or {}).get("id") == OWNER_ID


def parse_job(issue):
    if not authorized_author(issue) or issue.get("state") != "open" or "pull_request" in issue:
        return None
    try:
        job = json.loads(issue.get("body") or "")
    except (ValueError, TypeError):
        return None
    if not isinstance(job, dict) or set(job) != {"schema", "job_id", "operation"}:
        return None
    if (job["schema"] != SCHEMA or not isinstance(job["job_id"], str)
            or not JOB_ID.fullmatch(job["job_id"]) or not isinstance(job["operation"], str)
            or job["operation"] not in OPERATIONS):
        return None
    return job


def digest(job):
    return hashlib.sha256(json.dumps(job, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def decision_token(job):
    return f"BNSH-PC {job['job_id']} {digest(job)}"


def result_prefix(job):
    return f"BNSH-RESULT {decision_token(job)}"


def choose(issue, comments):
    """Only exact owner decisions for this immutable job content count."""
    job = parse_job(issue)
    if not job:
        return None, "invalid"
    token = decision_token(job)
    decision = "pending"
    for comment in sorted(comments, key=lambda c: c["id"]):
        if not authorized_author(comment):
            continue
        body = (comment.get("body") or "").strip()
        if body.startswith(result_prefix(job) + "\n"):
            return job, "completed"
        for action in ("APPROVE", "REJECT", "HOLD"):
            if body == f"{action} {token}":
                decision = action.lower()
    return job, decision


def execute(job, checkout):
    # No shell, model, issue-supplied command, path, script, URL, or secret access.
    if job["operation"] == "ping":
        return "PASS: outbound pairing round trip"
    if job["operation"] == "check-docs":
        present = all((checkout / p).is_file() for p in
                      ("docs/PRD.md", "docs/IMPLEMENTATION-ROADMAP.md"))
        return "PASS: required documents present" if present else "FAIL: required documents missing"
    raise ValueError("Unsupported operation")


class GitHub:
    def __init__(self, gh):
        self.gh = str(Path(gh).resolve(strict=True))
        self.env = dict(os.environ)
        for key in ("GH_TOKEN", "GITHUB_TOKEN", "GH_ENTERPRISE_TOKEN", "GITHUB_ENTERPRISE_TOKEN"):
            self.env.pop(key, None)
        self.env.update(GH_PROMPT_DISABLED="1", GH_NO_UPDATE_NOTIFIER="1", GH_HOST="github.com")

    def api(self, method, endpoint, *args):
        p = subprocess.run(
            [self.gh, "api", "--hostname", "github.com", "--method", method, endpoint, *args],
            env=self.env, stdin=subprocess.DEVNULL, capture_output=True, timeout=25, check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if p.returncode:
            raise RuntimeError("GitHub API call failed")
        return json.loads(p.stdout)

    def snapshot(self, number):
        path = f"repos/{REPO}/issues/{number}"
        issue = self.api("GET", path)
        comments = []
        for page in range(1, 6):
            batch = self.api("GET", f"{path}/comments?per_page=100&page={page}")
            if not isinstance(batch, list):
                raise RuntimeError("Unexpected comment response")
            comments.extend(batch)
            if len(batch) < 100:
                return issue, comments
        raise RuntimeError("Comment limit reached; rotate pairing issue")

    def post(self, number, body):
        return self.api("POST", f"repos/{REPO}/issues/{number}/comments", "-f", f"body={body}")


def poll(client, number, checkout):
    if client.api("GET", "user").get("id") != OWNER_ID:
        raise PermissionError("Wrong GitHub account")
    issue, comments = client.snapshot(number)
    job, decision = choose(issue, comments)
    if decision != "approve":
        return decision
    # Recheck immediately before the fixed action; never run content from the issue.
    again, status = choose(*client.snapshot(number))
    if again != job or status != "approve":
        return "changed"
    result = execute(job, checkout)
    client.post(number, result_prefix(job) + "\n" + result)
    return "reported"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--issue", type=int, required=True)
    parser.add_argument("--gh", required=True)
    parser.add_argument("--checkout", type=Path, required=True)
    parser.add_argument("--state", type=Path, required=True)
    args = parser.parse_args()
    if args.issue <= 0:
        parser.error("Issue number must be positive")
    args.state.mkdir(parents=True, exist_ok=True)
    if (args.state / "STOP").exists():
        return 0
    lock = args.state / "poll.lock"
    try:
        with lock.open("x", encoding="ascii") as f:
            f.write("active\n")
    except FileExistsError:
        return 1
    try:
        try:
            status = poll(GitHub(args.gh), args.issue, args.checkout)
            code = 0
        except Exception:
            # No remote response, raw errors, command output, or personal data is logged.
            status, code = "error", 1
        # Replace a single bounded status file, not an unbounded activity log.
        tmp = args.state / "status.tmp"
        tmp.write_text(json.dumps({"utc": datetime.now(timezone.utc).isoformat(),
                                   "status": status}), encoding="utf-8")
        tmp.replace(args.state / "status.json")
        print(f"BNSH PC bridge: {status}")
        return code
    finally:
        lock.unlink(missing_ok=True)


if __name__ == "__main__":
    sys.exit(main())
