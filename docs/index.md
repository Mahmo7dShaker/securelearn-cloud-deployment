# Documentation Index

## Current project status

SecureLearn is a Flask and PostgreSQL learning management system for cybersecurity awareness. It includes student learning flows, lesson and quiz progress tracking, and administrative content management.

As of 21 December 2026, the Linux VM is the authoritative runtime and Windows is used as a host-side test client. Stage 2 Docker has recorded acceptance and passed a repair-session recheck. Stage 3 Kubernetes passed runtime rechecks for two replicas, scale-out and recovery; owner and Integration Lead acceptance remain separate sign-off items. Stage 1 VM has a working systemd-managed Gunicorn service, active Nginx/PostgreSQL services, and successful host-side checks. Stage 4 Hybrid is deployed in namespace `securelearn-hybrid`: two Flask Pods use the Stage 2 image and authenticate to PostgreSQL on the VM. A new Mobile Security quiz result (database ID 3) was retrieved after both application Pods were deleted and recreated; see HYB-07. The technical test passed; formal reviewer sign-off remains distinct. Four-model runtime observations and limitations are recorded in `evidence/measurements/MEAS-2026-12-21-four-model-runtime-snapshot.md`. The later VM follow-up records a 0.066 s temporary four-worker time-to-first-health observation and a 0.860 s systemd Stop/Start-to-healthy observation; full VM reboot and four-independent-copy operator-effort measurements remain open. The comparison remains partially measured.

## Recommended reading order

1. [Project scope](project-scope.md)
2. [Architecture](architecture.md)
3. [Testing](testing.md)
4. [Security and risk assessment](security-and-risk-assessment.md)
5. [Deployment readiness](deployment-readiness-review.md)
6. [Stage plans](stages/)
7. [Architecture decisions](adr/)

## Document map

- `project-scope.md` — current application capabilities and exclusions.
- `architecture.md` — application structure and deployment architecture.
- `testing.md` — test strategy and execution requirements.
- `security-and-risk-assessment.md` — security controls and known risks.
- `deployment-readiness-review.md` — current deployment readiness and outstanding requirements.
- `measurements.md` — deployment comparison dimensions.
- `glossary.md` — project terminology.
- `awareness-content-sources.md` — content attribution and references.
- `team-roles-and-handoffs.md` and `handoff_log.md` — project coordination history.
- `stages/` — deployment-stage plans and acceptance records.
- `adr/` — architecture decision records.
- `history/` — archived reports and historical project notes; not the current source of truth.

## Evidence

Deployment evidence is stored under [../evidence](../evidence). Evidence must distinguish local development checks from deployment acceptance and must not contain credentials, tokens, or other secrets.

## Documentation standards

Use explicit status terms such as Planned, In Progress, Implemented, Tested, Accepted, Blocked, and Deprecated. Do not describe a deployment stage as complete without verifiable evidence. Keep operational instructions aligned with the active application and configuration.
