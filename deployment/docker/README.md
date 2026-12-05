# Stage 2 — Docker Workstream

**Status:** Planned; current Docker files are placeholders.
**Owner:** Container Engineer workstream.

Prepare Docker tooling, network/volume design, and draft configuration in parallel with Stage 1. Finalize the Dockerfile and build the Flask image only after receiving the accepted application handoff.

Target: run Flask and PostgreSQL as separate containers on one Docker network. Use a named PostgreSQL volume and prove data persists after container restart and recreation.

Handoff to Kubernetes: tested image tag/digest, port, startup contract, environment variables, health endpoint, image-loading instructions, test evidence, and known issues.

No Docker build or runtime acceptance is currently recorded.
