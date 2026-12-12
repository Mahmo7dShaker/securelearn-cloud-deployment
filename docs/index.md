# Documentation Index

## Project status

SecureLearn is a Flask and PostgreSQL learning management system for cybersecurity awareness. The application includes student learning flows, lesson and quiz progress tracking, and administrative content management.

The repository contains deployment configurations for Docker, VM, Kubernetes, and hybrid environments. The presence of deployment files does not by itself mean that each target has been deployed or accepted. Use the evidence directory and the stage documents for verified deployment status.

## Recommended reading order

1. [Project scope](project-scope.md)
2. [Architecture](architecture.md)
3. [Glossary](glossary.md)
4. [Testing](testing.md)
5. [Security and risk assessment](security-and-risk-assessment.md)
6. [Deployment readiness](deployment-readiness-review.md)
7. [Stage plans](stages/)
8. [Architecture decisions](adr/)

## Document map

- `project-scope.md` — current application capabilities and exclusions.
- `architecture.md` — application structure and deployment architecture.
- `testing.md` — test strategy and execution requirements.
- `security-and-risk-assessment.md` — security controls and known risks.
- `deployment-readiness-review.md` — deployment readiness and outstanding requirements.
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
