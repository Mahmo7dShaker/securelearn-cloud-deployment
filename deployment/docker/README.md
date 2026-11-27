# Stage 2 – Containers Workstream

Owner: Container Engineer

Prepare Docker tooling, network/volume design and draft configuration in parallel with Stage 1. Finalize the Dockerfile and build the Flask image only after receiving the accepted application handoff.

Run Flask and PostgreSQL as separate containers on one Docker network. Use a named PostgreSQL volume and prove data persists after container restart.

Handoff to Kubernetes Engineer: tested image tag, port, startup contract, environment variables, health endpoint, image-loading instructions and test evidence.
