# Consolidated project workspace

This workspace combines the latest Stage 2 Docker repository baseline with selected useful Stage 1 application handoff material from the separate feature-worktree copy.

## Source selection
- Base repository: securelearn-cloud-deployment-reconcile/stage2-docker on branch stage2-docker (latest verified commit before consolidation: 96f6777).
- Supplementary source: securelearn-cloud-deployment on feature/stage-1-app-handoff.
- The Stage 2 README, root Docker Compose, Docker evidence, test results, environment template, and deployment implementation were retained from the Stage 2 baseline.
- Added Stage 1 handoff documentation, ADRs, deployment-readiness/security/traceability references, stage guides, VM service example, Stage 1 smoke evidence, and the expanded application workstream README.

## Intentionally excluded
- .env and runtime logs from the feature worktree.
- Browser automation profile/cache folders (tmp-*).
- Python virtual environments and __pycache__.
- Local-only c.txt.
- Nested/older handoff ZIP archives.
- The Arabic PDF report from the feature worktree was left out of this consolidated code workspace; the original remains in the source folder.

## Notes
- The original source folders were not modified or deleted.
- Added files are currently uncommitted in this new working copy. Review them before committing or pushing.
- The existing Stage 2 Git history and branch are retained.

- Also incorporated the unique VM foundation and Stage 1 application guides from the documentation snapshot; duplicate snapshots of the full application in the parent folder were not copied.
