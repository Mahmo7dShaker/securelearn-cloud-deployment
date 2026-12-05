# SecureLearn Project Scope

## Purpose
SecureLearn is a cybersecurity-awareness quiz platform used to demonstrate four cloud deployment models for CET 322.

## In-scope functionality
- Awareness categories: Phishing, Password Security, MFA, Social Engineering, Safe Browsing, Malware/Ransomware Awareness, Data Privacy and AI-related Scams.
- Multiple-choice and short scenario-based questions.
- Automatic score out of 100.
- Correct/incorrect feedback with the correct answer and a concise educational explanation.
- Simple results summary: score, correct count and incorrect count.
- Persist quiz attempts/results and retrieve them through a basic results view.

## Deployment scope
The same two-component service (Flask application and PostgreSQL datastore) is deployed as a VM, two Docker containers, Kubernetes workload, and hybrid architecture.

## Explicit exclusions
No threat-intelligence feeds, IOC lookup, threat-actor tracking, SIEM/SOC monitoring, alert correlation, vulnerability prioritization, MITRE ATT&CK workflows, external scanning, penetration testing, advanced analytics, recommendation engine, authentication or personal profiles.

Use synthetic quiz content and test records only.
