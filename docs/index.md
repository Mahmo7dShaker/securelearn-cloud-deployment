# SecureLearn Documentation Index

## Current project status

SecureLearn is a Flask/PostgreSQL cybersecurity-awareness application with a four-stage cloud deployment roadmap and seven contributors.

- Application implementation: implemented and locally tested; see ../TEST_RESULTS.md.
- Stage 1 VM: In Progress; VM/Nginx deployment acceptance is not evidenced.
- Stage 2 Docker: Planned; current files are placeholders.
- Stage 3 Kubernetes: Planned; current manifests are placeholders.
- Stage 4 Hybrid: Planned; current configuration is a placeholder.
- Deployment performance comparison: Not measured; the five proposal-defined dimensions are listed in docs/measurements.md.

## Recommended reading order

1. project-scope.md
2. architecture.md
3. requirements-traceability-matrix.md
4. implementation-plan-full.md
5. stage-1-execution-plan-full.md
6. testing.md
7. security-and-risk-assessment.md
8. team-roles-and-handoffs.md and handoff_log.md
9. measurements.md
10. Stage-specific documents under stages/

## Document map

- project-scope.md — approved scope and exclusions.
- architecture.md — application architecture and deployment target designs.
- requirements-traceability-matrix.md — requirements, implementation, verification, evidence, and status.
- implementation-plan-full.md — project-wide execution plan.
- stage-1-execution-plan-full.md — detailed VM execution plan and acceptance gate.
- team-roles-and-handoffs.md — workstream responsibilities and dependencies.
- handoff_log.md — actual transfers and receiver decisions.
- testing.md — testing approach and current verification status.
- measurements.md — five proposal-defined comparison dimensions.
- deployment-readiness-review.md — final plan alignment and readiness blockers.
- security-and-risk-assessment.md — security controls, risks, and evidence status.
- glossary.md — terminology.
- documentation-standards.md — documentation methodology and quality rules.
- awareness-content-sources.md — content attribution and editorial references.
- adr/ — architecture decision records.
- stages/ — stage-specific status and acceptance summaries.

## Evidence locations

- ../TEST_RESULTS.md — current application verification summary.
- ../evidence/stage-1-vm/ — currently contains historical developer-workstation smoke-test evidence, not VM acceptance.
- Future deployment evidence belongs under the corresponding evidence/stage-* directory.

## Documentation rules

Use Planned, In Progress, Implemented, Tested, Accepted, Blocked, and Deprecated precisely. Distinguish local tests from deployment acceptance. Every material claim must link to implementation, test output, configuration, or evidence. Never add credentials or invented measurements.
