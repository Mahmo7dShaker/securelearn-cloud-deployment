# Security and Risk Assessment

## Assessment boundary

This document records observed application controls and deployment risks. It is not a penetration-test report, security certification, or claim of conformance to a framework. Controls marked implemented must still be tested in the target deployment environment.

## Assets

- Application source and deployment configuration.
- PostgreSQL question content and anonymous quiz attempts.
- SECRET_KEY and DATABASE_URL runtime values.
- VM, container, Kubernetes, and hybrid infrastructure.
- Build artifacts, evidence, and repository access.

## Implemented application controls

| Control | Implementation evidence | Verification status |
|---|---|---|
| CSRF validation | app/routes/main.py, app/__init__.py | Unit/integration tests recorded |
| Signed, expiring quiz snapshot (4 hours) | app/routes/main.py | Integrity tests recorded |
| Snapshot schema and answer validation | app/routes/main.py | Integrity tests recorded |
| Exact submitted-field validation and duplicate-field rejection | app/routes/main.py | Integrity tests recorded |
| Server-side scoring | app/scoring.py | Unit tests recorded |
| Parameterized database access | Route/database code | Code review; not an independent security audit |
| Jinja autoescaping | Server-rendered templates | Framework default; no independent audit |
| HttpOnly and SameSite=Lax session cookies | app/__init__.py | Configuration inspected |
| Production requires explicit SECRET_KEY | app/__init__.py | Unit/integrity test recorded |
| Secure cookie flag can be enabled through SESSION_COOKIE_SECURE=1 | app/__init__.py | Configuration inspected; deployment setting not verified |

## Trust boundaries and attack surface

- Browser to web entry point (planned Nginx/HTTP or HTTPS).
- Nginx to Gunicorn/Flask over loopback in Stage 1.
- Flask to PostgreSQL using DATABASE_URL.
- Kubernetes workload to VM-hosted PostgreSQL in Hybrid.
- Repository and build pipeline to deployment environments.

## Risks and mitigations

| Risk | Impact | Mitigation / required action | Status |
|---|---|---|---|
| Shared anonymous history and result URLs | Attempts are not private per user | Keep disclosure visible; do not collect sensitive data; do not describe result IDs as access control | Known design limitation |
| Secret leakage through .env, logs, screenshots, or Git | Unauthorized access | Keep secrets outside Git; use .env.example; redact evidence; run secret scanning before release | Ongoing hygiene |
| PostgreSQL exposed beyond required network | Database compromise | Stage 4 binds to the VM interface for the required path and restricts the observed Minikube source to 192.168.49.2/32; preserve the narrow allowlist | Current connectivity and authenticated SQL tested; revalidate if node/network changes |
| Missing TLS at public entry point | Traffic interception | Configure HTTPS and secure session cookies before public deployment | Not verified |
| Container runs with excessive privileges or mutable images | Container compromise | Use least privilege, pinned images, minimal base, non-root user where compatible, and image scanning | Planned |
| Kubernetes RBAC/Secrets/network policies incomplete | Cluster compromise or secret exposure | Define least-privilege RBAC, Secret handling, network restrictions, and workload security context | Planned |
| Cross-environment Hybrid connectivity | Expanded attack surface | Document route, PostgreSQL listener, allowed source and transport; test only the required path | Route and authenticated DB connectivity tested; transport encryption and broader policy review remain open |
| No independent penetration test | Unknown vulnerabilities remain | Schedule scoped security testing before production use | Not performed |

## Residual limitations

- No independent penetration test has been performed.
- No production TLS deployment has been accepted.
- Docker, Kubernetes, and Hybrid security controls are only partially verified. Stage 4 Secret references and restricted VM PostgreSQL source access are implemented and runtime-tested; RBAC, NetworkPolicy, transport encryption, and independent security testing are not claimed.
- Full manual accessibility and assistive-technology acceptance remain open; see TEST_RESULTS.md.
- Authentication is implemented for registered accounts through `/login`, password verification, signed-in sessions, and role-based administrator protection (`auth.login_required` / `auth.admin_required`). Administrator routes require the admin role. This is application-level evidence, not an independent authentication security audit.
- Quiz participation and result history still include anonymous/shared flows; anonymous result identifiers are not an access-control mechanism. Do not treat public result URLs as private user records.
- Password controls, account lockout behaviour, session lifecycle, and administrator account provisioning must be reviewed in the target deployment before production use.

## References

- NIST SP 800-218, Secure Software Development Framework: https://csrc.nist.gov/pubs/sp/800/218/final
- OWASP Application Security Verification Standard: https://owasp.org/www-project-application-security-verification-standard/
- OWASP Cheat Sheet Series: https://cheatsheetseries.owasp.org/

These references inform review topics; no certification or full compliance claim is made.
