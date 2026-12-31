# bnsh-ai — Implementation Roadmap

**Canonical roadmap** · 2026-12-14 · **NOT ASSESSED**

Repository: `binesheb/bnsh-ai`. Document actual scope, users, platforms, data classification, interfaces, integrations and lifecycle from repository evidence; unknowns remain NOT ASSESSED.

## Industry baseline

- [NIST SSDF SP 800-218 v1.1](https://csrc.nist.gov/pubs/sp/800/218/final): secure SDLC.
- [OWASP ASVS 5.0.0](https://asvs.owasp.org/), [OWASP Top 10](https://owasp.org/www-project-top-ten/) and [Cheat Sheets](https://cheatsheetseries.owasp.org/): web/API controls, with verification level chosen by risk.
- [CWE](https://cwe.mitre.org/): weakness classification.
- [SLSA v1.2](https://slsa.dev/spec/v1.2/) and [OpenSSF Scorecard](https://scorecard.dev/): source/build/release supply chain.
- Applicable [CIS Benchmarks](https://www.cisecurity.org/cis-benchmarks) and vendor hardening guidance.
- Adapt for installer, desktop, mobile, embedded, network, library or docs-only systems; this is not a certification claim.

## Requirements and architecture

- [ ] Locate authoritative PRD/product brief or record absence and whether needed.
- [ ] Trace requirements to source/config, tests and acceptance evidence.
- [ ] Reconcile stale/conflicting documentation and establish one authoritative source per topic.
- [ ] Document architecture, data flows, interfaces, trust boundaries, threat model and ADRs.
- [ ] Link related project, security, release, install and operations plans.

## Phased plan

| Phase | Deliverable / gate | Status |
|---|---|---|
| P0 Discovery | Inventory PRD, code, tests, dependencies, CI, deployment and docs | NOT ASSESSED |
| P1 Design | Architecture, threat model, data flows, ADRs, acceptance criteria | NOT ASSESSED |
| P2 Foundation | Reproducible build, config/secrets model, CI and test harness | NOT ASSESSED |
| P3 Implementation | Traceable delivery and acceptance tests | NOT ASSESSED |
| P4 Assurance | Security, SCA, static, integration, resilience and recovery checks | NOT ASSESSED |
| P5 Release | Version, release notes, SBOM, provenance/signing where feasible, deploy/rollback | NOT ASSESSED |
| P6 Operations | Monitoring, backup/restore, support and vulnerability response | NOT ASSESSED |

## Security and privacy

- [ ] Threat model assets, entry points, trust boundaries and abuse cases.
- [ ] Review authentication, authorization, least privilege and isolation where applicable.
- [ ] Validate inputs, file formats, injection defenses, rate limits and abuse controls.
- [ ] Scan secrets; protect credentials in source, logs, images, CI and artifacts.
- [ ] Review cryptography, key lifecycle, data minimization, retention, deletion and audit.
- [ ] Review dependencies, licenses, provenance, patch policy, CI permissions, protected branches and pinned workflows.
- [ ] Review host/container/network exposure, service accounts, filesystem permissions and backups.
- [ ] For firmware/device/installer: review signing, update integrity, rollback, privilege boundaries and recovery as relevant.
- [ ] Record findings with ID, severity, confidence, path/line, evidence, impact, control mapping, remediation, verification and residual risk.

## Quality and release gates

- [ ] Unit/integration/end-to-end and negative/authorization tests as relevant.
- [ ] Static analysis, lint/type checks, dependency/SCA, license and secret scans.
- [ ] IaC/container/device/configuration checks where applicable.
- [ ] SBOM and artifact integrity/provenance; signing where supported.
- [ ] Compatibility, performance and resilience checks as appropriate.
- [ ] Backup/restore, migration, rollback and DR rehearsal for stateful systems.
- [ ] Release requires CI evidence and no unresolved release-blocking findings.

## Operations and docs

Document prerequisites, install/configuration, ports/network flows, secrets, persistence, migrations, health checks, monitoring, backups/restore, updates, rollback, support and EOL. Maintain authoritative PRD, architecture/ADR, SECURITY, testing, deployment, operations and troubleshooting documents as needed; cross-link and avoid conflicting copies.

## Task register

Statuses: **NOT ASSESSED, OPEN, PLANNED, IN PROGRESS, BLOCKED, FIXED—UNVERIFIED, VERIFIED, ACCEPTED RISK**. VERIFIED requires implementation and test evidence, reviewer and date. Accepted risk requires rationale, approver and review date.

| ID | Task | Priority | Status | Acceptance evidence |
|---|---|---|---|---|
| ENG-001 | Repository and requirements baseline | High | NOT ASSESSED | Inventory and traceability |
| SEC-001 | Threat model and applicable security review | High | NOT ASSESSED | Threat model and mapped tests |
| QA-001 | Automated quality/security gates | High | NOT ASSESSED | Passing CI reports |
| OPS-001 | Deployment, rollback and recovery validation | High | NOT ASSESSED | Rehearsal or justified N/A |
| BNSH-CLI-001 | Local CLI/PowerShell command interaction: expose structured, explicitly authorized invocations through a scoped command runner; return bounded stdout, stderr, exit code and timeout status to ARIV, with operator-selected working directory and audit record. Default deny unknown commands, elevated access, secret access and destructive operations; never execute model-generated shell text automatically. | High | IN PROGRESS | Initial fixed Python/PowerShell diagnostics and interactive approval verified: [CI 52480303413](https://github.com/binesheb/bnsh-ai/actions/runs/52480303413) (2026-12-29; six jobs passed, all three Windows lanes 29 tests passed). PRD aligned. Remaining: approved structured command expansion, ARIV integration, persistent audit records, negative security tests and owner-device qualification. |

For each finding include severity, confidence, exact path/line, evidence, impact, standard mapping, remediation, verification, dependency, known owner and residual risk.

## Change control

Documentation-only changes may proceed. Production, credentials, personal data, network exposure, firmware, destructive migrations and persistent storage changes require explicit approval, backup, change plan and rollback. Do not claim fixes without implementation and verification. Reassess every audit cycle; preserve history.

## Review log

| Date | Result |
|---|---|
| 2026-12-14 | Baseline created; project-specific status NOT ASSESSED pending evidence-based audit |


## BNSH-QA-001 — Medium — clean-install CI test matrix fails during test collection
- **Status:** OPEN — release quality gate blocked.
- **Confidence:** High.
- **Evidence:** GitHub Actions run [49353595584](https://github.com/binesheb/bnsh-ai/actions/runs/49353595584) failed the pytest step on all six OS/Python matrix jobs. Logs show `ModuleNotFoundError: No module named 'training'` while collecting `tests/test_adaptation.py`, `tests/test_continuous_learning.py` and `tests/test_training_config.py`. `pyproject.toml` package discovery includes only `bnsh*`; the CI workflow installs `.[dev]`, while the tests import `training.*`.
- **Impact:** The repository's advertised cross-platform CI does not currently establish a passing test baseline. Training-related behavior is not validated in the clean CI environment.
- **Mapping:** NIST SSDF PW.8; reproducible-build and automated-test quality gate.
- **Remediation:** Decide whether `training` is a distributable package or repository-only tooling. If distributable, include it in package discovery and define its dependencies; if test-only, configure the test import path explicitly. Install the appropriate optional dependency group in CI. Avoid adding heavy ML dependencies to ordinary runtime installation unless required.
- **Verification:** clean editable install on all six matrix combinations collects and passes the training tests; runtime install remains minimal; lock/dependency behavior is reproducible.
- **Residual risk:** Training test coverage remains unexecuted in the failing CI runs.


## Audit reassessment — 2026-12-16

Scope reviewed this cycle: recursive default-branch tree (GitHub response `truncated=false`); PRD, README, architecture, security policy, canonical roadmap, Python runtime/catalog/installer, Control Center API and frontend, bootstrap scripts, CI, training/data-governance/autonomy documentation and selected tests. This is a targeted source review, not a complete line-by-line audit of every file.

### Findings

#### BNSH-SEC-001 — Medium — unauthenticated local Control Center API / CSRF exposure
- **Status:** OPEN
- **Confidence:** High
- **Evidence:** `control-center/backend/api.py`: `Handler.do_POST` accepts model-install and chat operations without an authentication or authorization check; `Handler._body` parses request bodies; `do_OPTIONS`/ `_json` allow the Control Center origin. `control-center/start.py` launches the UI and API on loopback ports 8787 and 8790. The frontend calls the API directly from `control-center/frontend/app.js`.
- **Impact/assets:** A web page visited in the same browser may be able to cause cross-origin requests to the loopback API even though browser CORS prevents reading responses. This could trigger local chat/model-install actions. Loopback binding reduces remote network exposure but is not a browser-origin or caller-authentication boundary.
- **Remediation:** Validate Host and Origin on every state-changing request; require a per-launch unpredictable CSRF token or authenticated local session; reject simple cross-site content types; bind UI/API to loopback only; use a restrictive Content-Security-Policy and explicit request methods/content types. Do not rely on CORS alone.
- **Verification:** Browser-driven tests from an untrusted origin cannot trigger chat or install; missing/invalid token, foreign Origin/Host and simple form submissions are rejected; legitimate Control Center operations continue to work.
- **Mapping:** CWE-352, CWE-306; OWASP ASVS 5.0 Level 2 (provisional local web/API profile), OWASP CSRF guidance.
- **Residual risk:** Same-user local malware or a compromised browser profile remains outside the protection provided by browser-origin checks.

#### BNSH-SEC-002 — Medium — unbounded local API request and operation resources
- **Status:** OPEN
- **Confidence:** High
- **Evidence:** `control-center/backend/api.py`: `Handler._body` trusts Content-Length and reads the declared number of bytes without an application limit; `ThreadingHTTPServer` is used in `main()`; model installation starts a new daemon thread per POST and stores every operation in the process-global `OPERATIONS` dictionary without a demonstrated bound or expiry.
- **Impact/assets:** Local API callers, including browser-origin-triggered requests if CSRF is not addressed, can consume memory, threads and CPU through oversized bodies or repeated requests.
- **Remediation:** Enforce a small documented request-body ceiling before reading; reject invalid/negative/missing lengths and unsupported transfer encodings; bound concurrent workers and queued installs; rate-limit operations; expire completed operation records; apply inference/install timeouts and cancellation.
- **Verification:** Oversized, malformed and repeated requests receive bounded errors; worker and operation counts remain under configured limits; legitimate installation and chat pass concurrency tests.
- **Mapping:** CWE-400, CWE-770; OWASP API resource-consumption guidance.
- **Residual risk:** A local user can still consume resources through other operating-system processes.

#### BNSH-SEC-003 — Medium — model artifact digest is optional
- **Status:** OPEN
- **Confidence:** High
- **Evidence:** `bnsh/model_catalog.py` models `sha256` as optional; `bnsh/installation.py` verifies the digest only when `expected_sha256` is truthy. The current `models/catalog.json` contains only planned models with empty artifact lists, so no currently listed model artifact is installable.
- **Impact/assets:** When artifacts are introduced, an entry without a digest can be installed without content-integrity verification. A digest fetched from the same compromised catalog does not independently authenticate the publisher.
- **Remediation:** Require a valid SHA-256 for every installable artifact and reject missing/malformed values; authenticate catalog/manifest publisher signatures using a separately trusted key; bind model ID, version, filename, size and digest; verify before promotion and support revocation/rollback.
- **Verification:** Catalog schema tests reject installable entries without a digest or signature; tampered artifacts and invalid signatures fail closed; valid signed artifacts install successfully.
- **Mapping:** CWE-345, CWE-353; SLSA provenance and artifact verification practices.
- **Residual risk:** Compromise of the trusted signing key or approved release pipeline requires separate revocation and incident response.

### Existing finding reassessment

- **BNSH-QA-001 — OPEN:** The existing roadmap records GitHub Actions run 49353595584 failing test collection because tests import `training.*` while setuptools discovery includes only `bnsh*`. This cycle confirmed that `pyproject.toml` still has `include = ["bnsh*"]`; no new successful CI run was executed. Keep the finding OPEN until a clean six-job matrix passes.
- No previously open finding was closed. No finding is VERIFIED.

### Requirements and architecture alignment
- PRD and README both describe the project as pre-alpha and state that no official ARIV foundation-model checkpoint has been released. The catalog currently contains planned ARIV entries with no artifacts; this is consistent with that release status.
- The continuous-learning module explicitly describes orchestration metadata only; no crawler, training executor or production model promotion was found in the inspected module. The autonomy documentation correctly keeps production weight changes manual by default.
- Bootstrap uses mutable `main` source via Git clone/pull and pip editable installation. A versioned, authenticated release/install channel with dependency lock and provenance remains a release-engineering task; do not describe bootstrap as reproducible or artifact-verified yet.
- Existing PRD, architecture, SECURITY policy, data-governance, autonomy and bootstrap documents were found. A separate duplicate roadmap was not created; this file remains canonical. `docs/roadmap.md` should be treated as a legacy/secondary roadmap and linked to this canonical document during a future documentation cleanup only after its contents are reconciled.

### Release gates and next tasks
1. **P0:** close BNSH-SEC-001 before exposing the Control Center to untrusted browsing contexts.
2. **P1:** close BNSH-SEC-002 with bounded request, worker and operation resources.
3. **P1:** close BNSH-SEC-003 before publishing any installable model artifact.
4. **P1:** resolve BNSH-QA-001 and demonstrate a clean six-job CI matrix.
5. **P1:** add SCA, secret and license scans, SBOM, and signed build provenance where feasible.
6. **P2:** pin bootstrap to a verified release/tag or signed manifest; provide rollback and update verification.
7. **P2:** add data-lineage, privacy/PII filtering, dataset license evidence and model-card release gates before real training data is accepted.

**Verification boundary:** source/configuration review only. No tests, builds, scans, browser exploit tests, model downloads, training jobs or production deployments were executed. No application code, model weights, credentials or infrastructure were changed.


## Audit reassessment — 2026-12-16 (scheduled cycle)

Fresh inventory: 56 unique accessible repositories after deduplicating 55 general-list entries plus affiliation results (54 owner, 1 collaborator, 1 organization member). No archived or zero-size repositories were returned. This is an inventory result, not 56 deep assessments.

### Additional finding

#### BNSH-SEC-004 — Medium — model artifact download has no enforced size ceiling
- **Status:** OPEN
- **Confidence:** High
- **Evidence:** `bnsh/model_catalog.py` defines `ModelArtifact.size_bytes` as optional metadata. `bnsh/installation.py`, `ModelInstaller._download_and_verify()`, streams response chunks into a temporary file until EOF without enforcing `size_bytes`, a configured maximum artifact size, or a cumulative byte limit.
- **Impact/assets:** A malformed or compromised model catalog endpoint/artifact source can cause unbounded disk consumption during installation. The existing 60-second urllib timeout is not a total download-size or total-transfer-duration bound.
- **Remediation:** Require a positive declared size and enforce an independently configured maximum; reject a conflicting Content-Length; count streamed bytes and abort before exceeding either limit; verify exact final size and SHA-256 before atomic promotion; ensure cleanup on every failure. Keep publisher signature/provenance verification (BNSH-SEC-003) as a separate authenticity control.
- **Verification:** Unit tests cover missing/negative/oversized declared sizes, absent or misleading Content-Length, chunked/over-limit responses, truncated content, digest mismatch and successful exact-size installation; temporary files are removed on failure and existing installed artifacts remain intact.
- **Mapping:** CWE-400, CWE-770; NIST SSDF PW.4/PW.8; SLSA artifact verification and supply-chain hardening practices.
- **Residual risk:** A trusted publisher can still publish a large artifact within the approved cap; operational disk quotas and free-space checks remain necessary.

### Reassessment of existing findings
- **BNSH-SEC-001 — OPEN:** Re-fetched `control-center/backend/api.py`. POST model-install and chat handlers still lack caller authentication/authorization and do not validate request Origin/Host or a per-launch CSRF token. UI/API are loopback-bound in their startup code; loopback does not itself prevent browser-origin abuse.
- **BNSH-SEC-002 — OPEN:** Re-fetched the API handler. `_body()` trusts Content-Length and reads without an application ceiling; installation starts a daemon thread per request and retains operation records in an unbounded process-global dictionary.
- **BNSH-SEC-003 — OPEN:** Re-fetched `bnsh/model_catalog.py` and `bnsh/installation.py`. SHA-256 remains optional and is only checked when truthy. The committed model catalog has no installable artifacts, so no current model artifact download was exercised.
- **BNSH-QA-001 — OPEN:** `pyproject.toml` still configures setuptools discovery as `include = ["bnsh*"]`, while training tests import `training.*`. No new CI run or test execution was performed in this cycle; prior failing run evidence remains the latest recorded evidence in this roadmap.

### Requirements and implementation consistency
- Re-fetched README, PRD, architecture, SECURITY policy, data-governance and autonomy documentation. The project remains pre-alpha and explicitly states that no official ARIV checkpoint has been released.
- Re-fetched CI, bootstrap scripts, package metadata, runtime, model catalog/installer, Control Center API and static server, training entry points, dataset schema and adaptation teacher/generator. No production crawler, complete training executor or automatic production checkpoint promotion was observed in the inspected modules; this matches the documented manual promotion boundary.
- Existing `docs/roadmap.md` remains a secondary/legacy roadmap; this document remains canonical. No duplicate roadmap was created.

### Priority gates
1. **P0:** close BNSH-SEC-001 before exposing Control Center to untrusted browsing contexts.
2. **P1:** bound request bodies, worker concurrency and operation retention (BNSH-SEC-002).
3. **P1:** require signed/authenticated model manifests and mandatory artifact digests (BNSH-SEC-003).
4. **P1:** enforce artifact size ceilings and exact-size verification (BNSH-SEC-004) before publishing installable artifacts.
5. **P1:** resolve BNSH-QA-001 with a passing clean six-job CI matrix.
6. **P1/P2:** add SCA, secret and license scanning, SBOM and signed build provenance; pin bootstrap to an authenticated release with rollback.
7. **P2:** add dataset PII/consent/license evidence, provenance, poisoning review and model-card/evaluation gates before accepting real training corpora.

**Verification boundary:** repository tree was retrieved recursively with `truncated=false`; selected source/configuration and documentation were fetched directly. This was a targeted source review, not line-by-line review of every file. No build, test, scan, browser exploit test, model download, training job or production deployment was executed. No code, model weights, credentials or infrastructure were modified. No finding is VERIFIED.


## Governance addendum — milestones, operations and observability

This addendum supplements the existing canonical roadmap. It does not claim implementation or verification of any control.

### Phased milestones and ownership

| Phase | Deliverable | Owner | Status | Dependencies | Acceptance evidence |
|---|---|---|---|---|---|
| 1. Requirements and design | Confirm lifecycle, PRD traceability, architecture, threat model and ADRs | NOT ASSIGNED | NOT ASSESSED | Product context | Reviewed requirement-to-component/test mapping and ADR record |
| 2. Implementation | Deliver prioritized features and remediation tasks with unit/integration/regression tests | NOT ASSIGNED | NOT ASSESSED | Phase 1 | Reproducible build and passing automated tests |
| 3. Security and quality | Complete SAST, SCA, secret, license, privacy and supply-chain reviews appropriate to project type | NOT ASSIGNED | NOT ASSESSED | Phase 2 | Scan evidence; critical/high findings dispositioned before release |
| 4. Release and operations | Validate deployment, rollback, monitoring, incident response and recovery | NOT ASSIGNED | NOT ASSESSED | Phase 3 | Release evidence, rollback rehearsal and restore evidence where stateful |

### Operations and observability

Define health checks, structured logs, metrics, error/latency or device-health signals, alert thresholds, audit events, escalation paths, retention limits and runbook links. Web services should monitor request/error/latency and authorization-denial rates; device/software-update projects should monitor update verification, activation, rollback and recovery; data-processing projects should monitor job freshness, failures and data-quality outcomes. Do not log credentials, tokens, personal data or raw customer/employee payloads unless explicitly necessary and protected. Current implementation and runtime evidence: NOT ASSESSED.

### Security and release gates

Use NIST SSDF SP 800-218 v1.1 as the SDLC baseline. For web/API components, select and document a proportionate OWASP ASVS 5.0.0 verification level and map applicable versioned requirements; classify weaknesses with CWE and use OWASP Top 10/Cheat Sheets. For other project types, use relevant CIS and platform/vendor hardening guidance. Review least-privilege CI, protected reviews, reproducible builds, unit/integration tests, SAST, SCA, secret scanning, license review, IaC/container scanning where applicable, SBOM, signed/provenanced artifacts where feasible, deployment/rollback and backup-restore evidence for stateful systems. Apply SLSA v1.2 and OpenSSF Scorecard practices proportionately. A checklist is not certification. Status remains NOT ASSESSED until test output, evidence reference, reviewer and date are recorded.


### Lifecycle script review — 2026-12-25

BNSH-BOOT-001 (medium, FIXED—UNVERIFIED): align Linux Python gate with pyproject 3.11–3.13, resolve relative virtualenv path before changing working directory, require clean main and expected origin for Windows bootstrap updates. BNSH-SEC-004 existing artifact preservation subcontrol (FIXED—UNVERIFIED): failed checksum must leave known-good destination intact; removed destination unlink and added regression. Existing size bound, authenticity and multi-artifact transaction gates remain OPEN. Acceptance: supported/unsupported runtimes and clean/dirty branch behavior on both platforms; failed download preserves bytes, temporary file cleaned. CI pending; no physical platform run or release. Reviewer: ChatGPT, 2026-12-25.

BNSH-BOOT-001 verification update: CI #143 all six jobs failed in collection of existing training tests (`ModuleNotFoundError: training`); repository root added to pytest discovery path without changing distributed package contents. Recheck exact follow-up CI. Existing artifact regression did not run in #143.

- Exact-commit verification: CI #144 https://github.com/binesheb/bnsh-ai/actions/runs/51782557602: 19 tests passed including existing-artifact preservation regression; 2 runtime compatibility failures (`model_info` missing and default backend test expectation). Artifact-preservation subcontrol regression verified, full bootstrap remains FIXED—UNVERIFIED and blocked by runtime contract tests. No real installer/model run.

### Runtime contract regression repair — 2026-12-28

BNSH-QA-002 — main code `cff38c7ac950cc11d1425ae2a4d6e93c46ee2c2f`, [CI 52145891332](https://github.com/binesheb/bnsh-ai/actions/runs/52145891332): the six matrix jobs failed pytest for two runtime contracts (`model_info` missing and conflicting tests for an identical development-runtime constructor). Proposed repair preserves the development CLI/mock behavior, adapts explicit legacy SDK Backend instances to the RuntimeManager, restores optional backend metadata, distinguishes an unconfigured real model from the intentional development mock and disallows silently falling back to a mock for unsupported named backends. Updated focused regression tests and SDK documentation. Local Python 3.12 compileall, direct assertions for explicit backend dispatch/metadata, mock selection, missing/unsupported backend and blank prompt, and CLI model-list/chat checks passed. Pytest was not installed in the local environment; full exact-commit six-job CI must pass before marking VERIFIED. No real model, production installation or release was run. Package-version alignment and existing security findings are outside this change.

- Verification update: [BNSH CI 52212347272](https://github.com/binesheb/bnsh-ai/actions/runs/52212347272) completed successfully on exact code commit `f7578edab1d9a1246fd9851234b7f0e59050e0e8`. All six Ubuntu/Windows Python 3.11–3.13 matrix jobs passed pytest and the CLI model-list step; Ubuntu Python 3.11 log reports 25 passing tests. BNSH-QA-002's runtime regression acceptance is VERIFIED at the source/CI level only. Real ARIV inference, hardware qualification, security findings and production/release acceptance remain open.


### PC–GitHub bridge pilot — 2026-12-30

- BNSH-PC-001: IMPLEMENTED — synthetic authorization and round-trip unit tests: 9 passed on Python 3.12/Linux. Adds fixed outbound polling, content-bound owner decisions, rejection/hold/replay checks, public-safe results, low-privilege Windows task installer, stop marker and documented rollback. Windows task registration, live CLI authentication, physical PC round trip and exact-commit CI are pending; no deployment or general command capability is claimed.
- BNSH-PC-002: HOLD — private task queue, separate least-privilege identity, protected approval/audit record, leasing/identity/revocation and recovery.
- BNSH-PC-003: PROPOSED — isolate approved coding/verification tasks and retain evidence without access to user data or credentials.
- BNSH-PC-004: PROPOSED — verified, approval-gated main-only publication and CI/rollback; no production deployment. See [PC bridge](pc-bridge.md) for limitations and acceptance.


- BNSH-PC-001 source verification: [CI run 52730959920](https://github.com/binesheb/bnsh-ai/actions/runs/52730959920) completed successfully at exact implementation commit `689d88d6b6e340da6e762c261e0c0576e5a308ee`: all six Ubuntu/Windows Python 3.11–3.13 jobs passed. Pairing issue [#3](https://github.com/binesheb/bnsh-ai/issues/3) awaits owner approval and physical-machine enrollment. The PowerShell installer/task has not been executed on the owner's Windows device; general coding tasks remain intentionally unavailable.



### BNSH-PC-002A — functional proof, 2026-12-30

- BNSH-PC-001: pairing protocol round-trip evidence received in [issue #3](https://github.com/binesheb/bnsh-ai/issues/3); not an independently authenticated physical-device identity.
- BNSH-PC-002: HOLD by owner; no private queue or security platform implementation.
- BNSH-PC-002A: APPROVED / IMPLEMENTED, physical verification pending. Fixed public repo + immutable pre-change baseline, commit-bound approval, temporary checkout/venv, existing pytest suite, bounded public result, explicit RunOnce mode without replacing the scheduled worker. Local regression: 14 bridge tests passed, Python 3.12/Linux. Hosted Windows smoke and six-job CI pending. Physical PC must run the pinned, reviewed bridge once and return a matching result. No general commands or production deployment.

- Exact implementation commit `b97a714d55eff1bd052dafdeaa9803215e016397`: [CI 52747020936](https://github.com/binesheb/bnsh-ai/actions/runs/52747020936) passed all six matrix jobs. Hosted Windows Python 3.12: 44 regression tests passed; the real fixed checkout/venv/pytest smoke returned `platform=Windows commit=63fcc9afe50e1dc181c377c4a7dfc55bcbeca719 stage=pytest exit=0 passed=39 failed=0 errors=0 skipped=0`. [Job #4](https://github.com/binesheb/bnsh-ai/issues/4) was created and the user's explicit BNSH-PC-002A approval recorded on their behalf in [comment 8220429578](https://github.com/binesheb/bnsh-ai/issues/4#issuecomment-8220429578). Await one-time RunOnce invocation on Skydive and matching result; hosted CI is not physical-PC evidence. BNSH-PC-002 remains HOLD.


### BNSH-CLI-010 — bind reviewed diagnostic to actual invocation (2026-12-31)

Existing BNSH-CLI-001 approval boundary and owner 18:09 IST direction for routine safe PRD work. Base `e9f69e6f0ddef53d8642dc4cfe76ec192e861ac0`. CLI previously compared the reviewed argv with a second resolution, then the runner resolved the executable a third time. Bind the reviewed fixed argv and canonical cwd to the runner's actual invocation check; fail closed before subprocess execution if either differs. Existing fixed read-only allowlist, local interactive approval, timeout, bounded output, environment restrictions and no-shell behavior unchanged. Mocked regression tests ensure mismatched argv and directory never invoke subprocess. No general commands, remote access, private queue, production host, deployment, release or signer authorization. Verify exact Windows/Ubuntu CI.

Verification: exact code `bf5fe9dfb30e6c858addc395605e0463a4d14124`, [BNSH CI 52966521701](https://github.com/binesheb/bnsh-ai/actions/runs/52966521701) passed all six hosted Windows/Ubuntu Python 3.11–3.13 jobs, including changed argv/cwd denial regressions. BNSH-CLI-010 VERIFIED at source/CI level; fixed diagnostic policy unchanged, no owner-PC run. Existing general execution/private queue/production release gates unchanged. Repository remains development alpha; no new GitHub release or model artifact published.
