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
