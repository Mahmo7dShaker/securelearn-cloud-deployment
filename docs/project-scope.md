# SecureLearn Project Scope

## Purpose
SecureLearn is a cybersecurity-awareness web application backed by PostgreSQL. The project develops and verifies the application first, then carries the same application/data contract through Docker, Kubernetes and Hybrid deployment.

## Stage 1 - Application-only scope
- Security Academy with 15 structured awareness modules.
- Ten quiz categories represented in the 32-question bank: 18 MCQ and 14 scenario-style questions.
- Topic selection and short category quizzes.
- Server-side answer validation and score out of 100.
- Correct/incorrect feedback, correct answer, and concise explanation.
- Anonymous saved attempts and retrieval of the latest 100 results.
- Immutable question/answer snapshots for stable historical review.
- PostgreSQL persistence for modules, categories, questions, attempts and answer snapshots.
- Unit/integrity tests, disposable-database verification and application handoff.

Stage 1 does not include Ubuntu deployment, VM provisioning, Nginx deployment, Docker, Kubernetes or Hybrid integration.

## Explicitly out of scope
No authentication or personal profiles, advanced analytics/charts, recommendations, awareness-level classifications, threat-intelligence ingestion, IOC investigation, threat-actor tracking, SIEM/SOC operations, alert correlation, vulnerability prioritization, MITRE ATT&CK workflows, external scanning, penetration testing, or unrelated security tools.

Quiz history is anonymous and shared by users of the same demonstration instance. It is not a private per-user dashboard. Do not submit personal data.

## Deployment stages after application delivery
- **Stage 2 - Docker:** Flask and PostgreSQL as separate containers on a shared Docker network, with persistent database volume.
- **Stage 3 - Kubernetes:** Flask Deployment/Service, two replicas, separate in-cluster PostgreSQL workload/service, self-healing and scale from two to four replicas.
- **Stage 4 - Hybrid:** Flask hosted on the Stage 3 Kubernetes cluster connects to PostgreSQL on a separately prepared Ubuntu VM.

## VM database foundation prerequisite for Stage 4
The Ubuntu/PostgreSQL VM needed by Hybrid is a separate infrastructure prerequisite, not Stage 1. Its setup, network access, database identity and evidence are documented in `docs/stages/vm-foundation.md` and `deployment/vm/`. It is not part of the application-only Stage 1 deliverable.

A planned topology or configuration file is not evidence of completed deployment. Each deployment stage requires its own acceptance evidence.

## Content provenance
Awareness modules and questions are adapted from:
https://github.com/Ksnaik1702/Cybersecurity-Awareness-Threat-Intelligence-Dashboard

The project team reports contributor permission. The inspected source repository did not expose a root LICENSE file; retain attribution and the separate permission record. Selected wording was checked against official NIST/CISA guidance; see `awareness-content-sources.md`.

Use educational content and synthetic test records only.
