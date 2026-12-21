# HYB-07 — New Quiz Submission Persists After Both Application Pods Are Recreated

**Date:** 2026-12-21
**Environment:** Authoritative Ubuntu Linux VM; Minikube Stage 4 namespace `securelearn-hybrid`
**Purpose:** Verify that a newly submitted quiz result is stored in the VM-hosted PostgreSQL database and remains available after both Hybrid application Pods are deleted and recreated.

## Test procedure

1. Open the Hybrid application through the Kubernetes NodePort and sign in using the existing test account.
2. Complete and submit a new **Mobile Security** quiz.
3. Confirm the application displays the new attempt in **My Results**.
4. Query the VM-hosted PostgreSQL database for the new result.
5. Delete both application Pods selected by `app=securelearn-web` in namespace `securelearn-hybrid`.
6. Wait for the Deployment rollout to complete and verify that two replacement Pods are Ready.
7. Query PostgreSQL again for the same result ID.
8. Run the NodePort health check and confirm application/database connectivity.

## Observed results

| Check | Observed result |
|---|---|
| Quiz submitted | Mobile Security |
| Attempt shown by application | #3 |
| Displayed score | 33/100 |
| Submission timestamp | 2026-12-21 00:22:48.837079 |
| PostgreSQL result ID | 3 |
| PostgreSQL status | `submitted` |
| Pod deletion | Both Stage 4 application Pods deleted |
| Replacement rollout | Successful |
| Replacement Pods | `securelearn-web-859b6d48d9-c4wvb` and `securelearn-web-859b6d48d9-k8dch`, both `1/1 Running` |
| Post-recreation database query | The same result with ID 3 was returned |
| Final health check | User confirmed successful; expected payload is application `ok`, database `connected` |

## Evidence and redaction

- The application **My Results** screenshot shows Mobile Security, attempt #3, score 33/100, and the submission timestamp.
- The terminal transcript shows the two old Pods deleted, the Deployment successfully rolled out, and two replacement Pods in `1/1 Running` state.
- The PostgreSQL query returned the new result with ID 3 after Pod recreation.
- The raw query output contained `attempt_token` and `access_token` columns. Their values are intentionally omitted from this evidence. Do not attach the unredacted terminal output or screenshot to the public repository.
- No credential, token, password, or secret value is recorded here.

## Conclusion

**Tested — Passed.** A new quiz result was submitted and stored in the VM-hosted PostgreSQL database. Both Stage 4 application Pods were then deleted and recreated. The same database result (ID 3) remained retrievable after the replacement Pods became Ready. This verifies that the result is not dependent on the lifetime or local filesystem of either application Pod.

This is an application-Pod recreation test, not a VM power-loss or database-server recovery test. The database itself remained running on the VM throughout the test.
