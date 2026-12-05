# SecureLearn Project Scope

## Purpose

SecureLearn is a cybersecurity-awareness web application and PostgreSQL data service. The project demonstrates how the same application and data service can be deployed, operated, verified, and compared across four deployment models.

## In-scope application functionality

- Security Academy with 15 structured awareness modules.
- Ten quiz topics represented in the 32-question reference bank.
- Topic selection followed by a short quiz containing the 3–4 available questions in that topic (maximum 10).
- 14 scenario-style questions and 18 direct knowledge MCQs, each labelled accurately.
- Server-side answer validation and automatic score out of 100.
- Correct/incorrect feedback, correct answer, and concise educational explanation.
- Anonymous saved attempts and retrieval of the latest 100 results.
- Immutable question/answer snapshots so historical review remains stable when the live question bank changes.
- PostgreSQL persistence for modules, categories, questions, attempts, and answer snapshots.

## Explicitly out of scope

No user authentication or personal profiles, advanced analytics/charts, awareness-level classifications, recommendation engines, threat-intelligence ingestion, IOC investigation, threat-actor tracking, SIEM/SOC operations, alert correlation, vulnerability prioritization, MITRE ATT&CK workflows, external scanning, penetration testing, or unrelated security tools.

Quiz history is anonymous and shared by users of the same demonstration instance. It is not a private personal dashboard. Do not submit personal data.

## Deployment scope

The same application and required data service are carried through:

1. Virtual Machine deployment.
2. Docker container deployment.
3. Kubernetes deployment.
4. Hybrid deployment, using the Kubernetes-hosted application with PostgreSQL on the Stage 1 VM.

The exact topology and acceptance criteria for each stage are documented separately. A planned topology is not evidence of deployment completion.

## Content provenance

Awareness module and question data are adapted from:
https://github.com/Ksnaik1702/Cybersecurity-Awareness-Threat-Intelligence-Dashboard

The project team reports contributor permission. The inspected source repository did not expose a root LICENSE file; retain attribution and the separate permission record. Selected question wording was checked against official NIST/CISA guidance; see awareness-content-sources.md.

Use educational content and synthetic test records only.
