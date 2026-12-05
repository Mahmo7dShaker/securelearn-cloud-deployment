# SecureLearn Application Scope

## Purpose

SecureLearn is a focused cybersecurity-awareness web application backed by PostgreSQL. This document defines the application-only scope; deployment models and infrastructure are planned and accepted separately.

## In-scope application functionality

- Security Academy with 15 structured awareness modules.
- Ten quiz categories represented in the 32-question reference bank.
- Topic selection and short category quizzes.
- 14 scenario-style questions and 18 direct knowledge MCQs.
- Server-side answer validation and automatic score out of 100.
- Correct/incorrect feedback, correct answer, and concise explanation.
- Anonymous saved attempts and retrieval of the latest 100 results.
- Immutable question/answer snapshots for stable historical review.
- PostgreSQL persistence for modules, categories, questions, attempts, and answer snapshots.

## Explicitly out of scope

No authentication or personal profiles, advanced analytics/charts, recommendation engines, awareness-level classifications, threat-intelligence ingestion, IOC investigation, threat-actor tracking, SIEM/SOC operations, alert correlation, vulnerability prioritization, MITRE ATT&CK workflows, external scanning, penetration testing, or unrelated security tools.

Quiz history is anonymous and shared by users of the same demonstration instance. It is not a private per-user dashboard. Do not submit personal data.

## Delivery boundary

Application development and application handoff do not include VM provisioning, Ubuntu deployment, Nginx configuration/deployment, Docker, Kubernetes, or Hybrid integration. These belong to their respective deployment workstreams. Passing application tests does not constitute deployment acceptance.

## Content provenance

Awareness modules and questions are adapted from:
https://github.com/Ksnaik1702/Cybersecurity-Awareness-Threat-Intelligence-Dashboard

The project team reports contributor permission. No root LICENSE file was visible in the inspected source repository; retain attribution and the separate permission record. Editorial references are listed in awareness-content-sources.md.

Use educational content and synthetic test records only.
