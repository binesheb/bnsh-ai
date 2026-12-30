# PC–GitHub bridge pilot (BNSH-PC-001)

**Purpose:** connect the owner's Windows user session to a GitHub-backed approval
queue using outbound authenticated HTTPS. This is a pairing proof, not an
autonomous coding engine or remote-control service.

## Architecture and approval

- GitHub is the project source of truth; BNSH.ai handles coordination and approved
  changes. The existing Windows AI Agent stays loopback-only and read-only.
- A dedicated public issue in this repository contains **only synthetic jobs**.
  Do not put proprietary projects, employee/customer records, private filenames,
  access tokens, hostnames, or machine inventory in the issue or its comments.
- The worker polls just that issue, using the locally authenticated GitHub CLI.
  It verifies the repository owner's numeric GitHub ID, issue author, open
  state, exact schema, and operation allowlist. No issue text becomes a command
  or an executable path. The pairing operations are `ping` and
  `check-docs` (a local existence check for canonical documents). The separate,
  explicitly enabled `test-repo` POC is documented below.
- The issue body is raw JSON with exactly these fields:

  ```json
  {"schema":"bnsh-pc-v1","job_id":"0123456789abcdef0123456789abcdef","operation":"ping"}
  ```

  Generate a fresh random 32-hex job ID for each proposal. Canonicalize with
  Python `json.dumps(job, sort_keys=True, separators=(",", ":"))`, UTF-8 encode,
  then compute SHA-256. The owner comments exactly
  `APPROVE BNSH-PC <job_id> <sha256>`, `REJECT BNSH-PC <job_id> <sha256>`
  or `HOLD BNSH-PC <job_id> <sha256>`. The most recent matching owner
  decision by comment ID is authoritative; changed content invalidates approval.
  The worker rechecks before the fixed operation. A prior matching owner result
  prevents repeating that job. A result is an ordinary public issue comment,
  not a cryptographically attested device identity.
- The GitHub account and CLI credential are the user's; this pilot is **not**
  a separation-of-duties boundary against compromised owner credentials. A
  separate scoped worker identity and private task queue are mandatory before
  enabling general builds or repository writes. Do not give an AI unrestricted
  access to the GitHub CLI credential.

## One-time Windows activation

Use the reviewed commit of this repository and PowerShell as the regular
Windows user (not administrator). Prerequisites: Git, Python 3.11–3.13 and the
official GitHub CLI. If needed, install GitHub CLI using
`winget install --id GitHub.cli --exact`, reopen PowerShell, and authenticate
locally:

```powershell
gh auth login --hostname github.com --web
```

Never copy/paste credentials into chat or a GitHub issue.

Clone the repository to a dedicated folder, check out the reviewed commit,
and inspect `tools/install-pc-bridge.ps1` and `tools/pc_bridge.py`. Use the
number of the dedicated synthetic pairing issue:

```powershell
Set-ExecutionPolicy -Scope Process RemoteSigned
.\tools\install-pc-bridge.ps1 -Issue <NUMBER>
```

The script verifies the current GitHub login and polls once, copies the worker
into `%LOCALAPPDATA%\BNSH\pc-bridge`, and registers a limited, current-user
Windows Scheduled Task every five minutes. No incoming port, administrator
privilege, automatic code update, or automatic model download is required.
It runs only while that user is signed in, the PC is awake, and network access
is available. The worker publishes only a fixed result string after an
owner approval; it otherwise remains quiet. The scheduler's execution
time limit is four minutes.

## Operation and recovery

```powershell
Get-ScheduledTask -TaskName 'BNSH AI GitHub Bridge'
Get-Content "$env:LOCALAPPDATA\BNSH\pc-bridge\state\status.json"
Start-ScheduledTask -TaskName 'BNSH AI GitHub Bridge'
```

Stop (kill switch) and uninstall:

```powershell
New-Item -ItemType File -Force "$env:LOCALAPPDATA\BNSH\pc-bridge\state\STOP"
Stop-ScheduledTask -TaskName 'BNSH AI GitHub Bridge'
Unregister-ScheduledTask -TaskName 'BNSH AI GitHub Bridge' -Confirm:$false
```

The installer deliberately refuses to replace an existing scheduled task.
If a process crash leaves a lock, stop the task and confirm no worker process
is running before removing `state\poll.lock`. Review updates before installing.
The copied worker does not auto-update from GitHub. Recovering from a failed
POST checks for the result comment before starting another fixed action;
this does not provide exactly-once guarantees for future non-idempotent
operations. Only one enrolled worker should use the synthetic job issue.

## Verification and next steps

Run `python -m unittest discover -s tests -p test_pc_bridge.py -v`. Synthetic
tests cover authorization, exact digest, reject/hold, replay, changed
approval, wrong user identity and no content disclosure. Windows Scheduled
Task registration, live GitHub CLI credentials, and the full physical-PC
round trip must be validated on the enrolled machine before claiming pairing.

Next approval gates:

1. BNSH-PC-002 (HOLD): private queue and separate least-privilege worker identity,
   durable job state/leases, protected approval record, device enrollment,
   encrypted audit history, replay/revocation and offline recovery.
2. BNSH-PC-003: isolated development workspace per approved job, verified
   base SHA, approved model/runtime integration, no access to personal files
   or credentials, bounded test execution, and evidence.
3. BNSH-PC-004: verified patch publication to the authorized repository/main
   only, with required CI, explicit scope approval, no force push and
   rollback. Production deployment, credentials, security policy changes and
   releases require their own approvals. No public self-hosted Actions runner
   on the personal PC.



## Functional proof: BNSH-PC-002A (approved, before hardening)

BNSH-PC-002 is on hold. The one-time `test-repo` job fetches only the public
`binesheb/bnsh-ai` repository at the reviewed pre-change commit
`63fcc9afe50e1dc181c377c4a7dfc55bcbeca719`. Its raw JSON body must contain
exactly schema, job_id, operation and commit; the commit is included in the
owner approval digest. Other SHAs, repositories, commands and paths are rejected.

Use a fresh dedicated issue, preserving the original pairing evidence in #3.
The existing decision and result format is unchanged. On the actual Windows
PC (preferably Skydive), clone the reviewed bridge revision into a separate
directory, check out the exact bridge commit, inspect the changed script,
and run from a normal PowerShell session:

```powershell
.\tools\install-pc-bridge.ps1 -Issue <POC_ISSUE_NUMBER> -RunOnce
```

The explicit RunOnce option preserves the installed scheduler/worker and
respects its STOP marker. No existing personal checkout is modified. The
worker authenticates via existing gh login, checks exact owner approval twice,
fetches the pinned commit into a temporary directory, checks HEAD, creates
a separate Python virtual environment, installs only pytest and its
dependencies from PyPI, and executes the existing full test suite. Temporary
workspace/config and a reduced child environment avoid inheriting CLI tokens
and normal user configuration. This is workspace/dependency isolation, not a
host-level sandbox: only the reviewed baseline is authorized. No general
command execution or production deployment is enabled. Routine four-minute
scheduled polling cannot execute this long-running POC.

The result comment contains only PASS/FAIL, platform class, commit SHA,
stage, exit code, and passed/failed/error/skipped counts (or categorical
failure). No raw output, local path or machine name is posted. Each subprocess
has a timeout. A failed result requires a fresh job ID and approval for a retry.
The result is not cryptographic proof of a specific physical machine; verify
it was initiated on Skydive. Hosted Windows CI is separate evidence and must
not be treated as physical-PC execution. Until a matching actual-PC result
exists, BNSH-PC-002A remains physically unverified.

Existing public queue caveat remains: no proprietary content. The paused
private queue/worker separation milestone can resume only after the
functional proof and further approval.
