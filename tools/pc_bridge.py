"""Outbound, approval-gated BNSH PC pairing pilot; no remote shell or file uploads."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import shutil
import tempfile
import xml.etree.ElementTree as ET
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = "binesheb/bnsh-ai"
OWNER_ID = 31845423
SCHEMA = "bnsh-pc-v1"
OPERATIONS = {"ping", "check-docs", "test-repo"}
# Only the reviewed baseline that existed before BNSH-PC-002A was approved.
TEST_COMMIT = "63fcc9afe50e1dc181c377c4a7dfc55bcbeca719"
TEST_URL = "https://github.com/binesheb/bnsh-ai.git"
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
    if not isinstance(job, dict) or not {"schema", "job_id", "operation"} <= set(job):
        return None
    if (job["schema"] != SCHEMA or not isinstance(job["job_id"], str)
            or not JOB_ID.fullmatch(job["job_id"]) or not isinstance(job["operation"], str)
            or job["operation"] not in OPERATIONS):
        return None
    if job["operation"] == "test-repo":
        if set(job) != {"schema", "job_id", "operation", "commit"} or job["commit"] != TEST_COMMIT:
            return None
    elif set(job) != {"schema", "job_id", "operation"}:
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


def test_environment(root):
    """Keep the test process away from inherited tokens and user configuration.

    A temporary workspace/venv is dependency isolation, not an OS security sandbox.
    """
    env = {key: os.environ[key] for key in
           ("PATH", "SystemRoot", "WINDIR", "SYSTEMROOT", "ComSpec", "COMSPEC",
            "PATHEXT", "ProgramFiles", "PROGRAMFILES", "LANG", "LC_ALL")
           if key in os.environ}
    home = root / "home"
    home.mkdir()
    tmp = root / "tmp"
    tmp.mkdir()
    env.update(HOME=str(home), USERPROFILE=str(home), APPDATA=str(home),
               LOCALAPPDATA=str(home), XDG_CONFIG_HOME=str(home), TMP=str(tmp),
               TEMP=str(tmp), TMPDIR=str(tmp), GIT_CONFIG_NOSYSTEM="1",
               GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT="0",
               PYTEST_DISABLE_PLUGIN_AUTOLOAD="1", PIP_CONFIG_FILE=os.devnull,
               PYTHONNOUSERSITE="1", PYTHONUTF8="1")
    return env


def _run(argv, cwd, env, timeout, capture=False):
    return subprocess.run(argv, cwd=cwd, env=env, timeout=timeout, check=False,
                          stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE if capture else subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL,
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def run_repo_tests(job):
    """Fetch and test one immutable, explicitly approved public baseline."""
    if job.get("operation") != "test-repo" or job.get("commit") != TEST_COMMIT:
        raise ValueError("Unsupported test job")
    platform = "Windows" if os.name == "nt" else "non-Windows"
    prefix = f"platform={platform} commit={TEST_COMMIT}"
    git = shutil.which("git")
    if not git:
        return f"FAIL: {prefix} stage=git-missing"
    stage = "workspace"
    try:
        with tempfile.TemporaryDirectory(prefix="bnsh-pc-test-") as directory:
            root = Path(directory)
            env = test_environment(root)
            checkout = root / "checkout"
            checkout.mkdir()
            # No credential helper, user git config, hooks, submodules, or shell.
            git_cmd = [str(Path(git).resolve()), "-c", "credential.helper=",
                       "-c", "core.hooksPath=" + str(root / "no-hooks")]
            steps = [
                ("git-init", git_cmd + ["init", "--quiet"], checkout, 30),
                ("fetch", git_cmd + ["fetch", "--no-tags", "--depth=1", TEST_URL, TEST_COMMIT], checkout, 120),
                ("checkout", git_cmd + ["checkout", "--detach", "--quiet", "FETCH_HEAD"], checkout, 60),
            ]
            for stage, argv, cwd, timeout in steps:
                result = _run(argv, cwd, env, timeout)
                if result.returncode:
                    return f"FAIL: {prefix} stage={stage} exit={result.returncode}"
            stage = "verify-commit"
            result = _run(git_cmd + ["rev-parse", "HEAD"], checkout, env, 30, capture=True)
            if result.returncode or result.stdout.strip() != TEST_COMMIT.encode("ascii"):
                return f"FAIL: {prefix} stage={stage}"
            stage = "venv"
            venv = root / "venv"
            result = _run([sys.executable, "-I", "-m", "venv", str(venv)], root, env, 120)
            if result.returncode:
                return f"FAIL: {prefix} stage={stage} exit={result.returncode}"
            python = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
            stage = "dependencies"
            result = _run([str(python), "-I", "-m", "pip", "--isolated", "install",
                           "--disable-pip-version-check", "--no-input", "--only-binary=:all:",
                           "--index-url", "https://pypi.org/simple", "pytest>=8.3,<10"],
                          root, env, 240)
            if result.returncode:
                return f"FAIL: {prefix} stage={stage} exit={result.returncode}"
            stage = "pytest"
            report = root / "pytest.xml"
            result = _run([str(python), "-m", "pytest", "-q", "--junitxml=" + str(report)],
                          checkout, env, 180)
            # Publish numbers only; never publish raw output, XML, paths or credentials.
            if not report.is_file() or report.stat().st_size > 2_000_000:
                return f"FAIL: {prefix} stage={stage} exit={result.returncode} report=missing-or-large"
            suites = ET.parse(report).getroot().iter("testsuite")
            counts = {key: 0 for key in ("tests", "failures", "errors", "skipped")}
            for suite in suites:
                for key in counts:
                    counts[key] += int(suite.attrib.get(key, "0"))
            passed = counts["tests"] - counts["failures"] - counts["errors"] - counts["skipped"]
            if not 0 <= passed <= counts["tests"] <= 10000 or any(n < 0 for n in counts.values()):
                return f"FAIL: {prefix} stage={stage} report=invalid"
            outcome = "PASS" if result.returncode == 0 and passed > 0 and not (
                counts["failures"] or counts["errors"]) else "FAIL"
            return (f"{outcome}: {prefix} stage={stage} exit={result.returncode} "
                    f"passed={passed} failed={counts['failures']} errors={counts['errors']} "
                    f"skipped={counts['skipped']}")
    except subprocess.TimeoutExpired:
        return f"FAIL: {prefix} stage={stage} timeout"
    except (OSError, ValueError, ET.ParseError):
        return f"FAIL: {prefix} stage={stage} local-error"


def execute(job, checkout):
    # No shell, model, issue-supplied command, path, script, URL, or secret access.
    if job["operation"] == "ping":
        return "PASS: outbound pairing round trip"
    if job["operation"] == "check-docs":
        present = all((checkout / p).is_file() for p in
                      ("docs/PRD.md", "docs/IMPLEMENTATION-ROADMAP.md"))
        return "PASS: required documents present" if present else "FAIL: required documents missing"
    if job["operation"] == "test-repo":
        return run_repo_tests(job)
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


def poll(client, number, checkout, *, allow_test=False):
    if client.api("GET", "user").get("id") != OWNER_ID:
        raise PermissionError("Wrong GitHub account")
    issue, comments = client.snapshot(number)
    job, decision = choose(issue, comments)
    if decision != "approve":
        return decision
    if job["operation"] == "test-repo" and not allow_test:
        return "test-mode-required"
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
    parser.add_argument("--allow-test", action="store_true", help="Enable the pinned one-time test POC")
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
            status = poll(GitHub(args.gh), args.issue, args.checkout, allow_test=args.allow_test)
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

