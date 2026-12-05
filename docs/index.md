# SecureLearn Documentation Index

## Current project status
SecureLearn is a Flask/PostgreSQL awareness application followed by a three-stage deployment roadmap.

- **Stage 1 - Application:** implemented and locally tested; receiver acceptance is pending PR #2 review.
- **Stage 2 - Docker:** planned; configuration requires implementation and runtime verification.
- **Stage 3 - Kubernetes:** planned; manifests and in-cluster database workload require implementation and Minikube verification.
- **Stage 4 - Hybrid:** planned; cross-environment connectivity and persistence acceptance remain open.
- **Hybrid VM database foundation:** separate infrastructure prerequisite for Stage 4; not Stage 1.
- **Deployment measurements:** Not measured; see `measurements.md`.
- **Accessibility:** full manual WCAG 2.2 AA and verified screen-reader acceptance remain open.

## Recommended reading order
1. `project-scope.md`
2. `architecture.md`
3. `requirements-traceability-matrix.md`
4. `implementation-plan-full.md`
5. `stage-1-execution-plan-full.md`
6. `testing.md`
7. `security-and-risk-assessment.md`
8. `team-roles-and-handoffs.md` and `handoff_log.md`
9. `measurements.md`
10. Stage documents under `stages/`

## Document map
- `project-scope.md` - Stage 1 application-only boundary and deployment stages.
- `architecture.md` - application architecture and target deployment designs.
- `requirements-traceability-matrix.md` - Stage 1 application criteria, VM foundation prerequisite, and Stage 2-4 requirements.
- `implementation-plan-full.md` - project-wide execution plan.
- `stage-1-execution-plan-full.md` - Stage 1 application plan and acceptance gate.
- `vm-foundation-plan.md` - separate VM/PostgreSQL prerequisite needed for Hybrid.
- `team-roles-and-handoffs.md` - workstream responsibilities and dependencies.
- `handoff_log.md` - actual transfers and receiver decisions.
- `testing.md` - test strategy and current verification status.
- `measurements.md` - five evaluation dimensions.
- `deployment-readiness-review.md` - stage readiness and blockers.
- `security-and-risk-assessment.md` - controls, risks and evidence status.
- `stages/` - Stage 1 application, VM foundation prerequisite, and Stage 2-4 status/acceptance.
- `adr/` - architecture decision records.

## Evidence locations
- `../TEST_RESULTS.md` - current application verification summary.
- `../evidence/application/` - application-local smoke-test evidence.
- `../evidence/vm-foundation/` - reserved for actual Hybrid VM prerequisite evidence.
- Other deployment evidence belongs under `../evidence/stage-2-docker/`, `../evidence/stage-3-kubernetes/`, and `../evidence/stage-4-hybrid/`.

Use Planned, In Progress, Implemented, Tested, Accepted, Blocked and Deprecated precisely. Evidence paths are not evidence until actual results are retained and reviewed.
