# SecureLearn Architecture

## Architecture status

Stage 1 is the application-only Flask/PostgreSQL deliverable. The VM database foundation used by Stage 4 Hybrid is a separate infrastructure prerequisite. Docker, Kubernetes and Hybrid diagrams below describe target designs, not verified deployments.

## Current application and Stage 1 boundary

```mermaid
flowchart LR
    User[Browser user] --> App[SecureLearn Flask application]
    App --> DB[(PostgreSQL)]
```

Stage 1 implements and verifies the Flask application and its PostgreSQL data contract locally. It does not include VM/Ubuntu provisioning, Nginx deployment, Docker, Kubernetes or Hybrid integration.

## Stage 2 ? Docker target

```mermaid
flowchart TB
    User[Browser] --> Published[Published application port]
    subgraph DockerNetwork[Shared Docker network]
        Flask[Flask application container]
        Postgres[(PostgreSQL container)]
        Flask -->|service DNS / DB connection| Postgres
    end
    Volume[(Named database volume)] --- Postgres
```

Build a Docker image for Flask. Run Flask and PostgreSQL as two containers on the same Docker network. Attach a volume to preserve PostgreSQL data across container restarts.

## Stage 3 ? Kubernetes target

```mermaid
flowchart TB
    User[Browser / local test client] --> Access[Minikube Service access]
    Access --> FlaskSvc[Kubernetes Service: Flask]
    FlaskSvc --> FlaskDeploy[Flask Deployment: 2 replicas]
    FlaskDeploy --> DBService[PostgreSQL internal Service]
    DBService --> DBWorkload[Separate PostgreSQL in-cluster workload]
```

Use Minikube. Flask runs as a Deployment with two replicas behind a Kubernetes Service. PostgreSQL is a separate in-cluster workload exposed through an internal Service. Demonstrate Pod replacement after deletion and scale Flask from two to four replicas with one command.

## Hybrid VM database foundation prerequisite

The Stage 4 target requires PostgreSQL on a separately prepared Ubuntu VM. That VM/database foundation is not Stage 1 and must be prepared and accepted as a prerequisite to Hybrid. Restrict database access to the required network path and never commit credentials.

## Stage 4 ? Hybrid target

```mermaid
flowchart TB
    User[Browser / test client] --> FlaskSvc[Kubernetes Flask Service]
    FlaskSvc --> FlaskPods[Flask Deployment on Stage 3 cluster]
    FlaskPods -->|VM reachable IP / PostgreSQL| VMDB[(PostgreSQL on Hybrid VM database foundation)]
```

The containerized Flask application runs as a Deployment on the Stage 3 Kubernetes cluster and connects to PostgreSQL on the separately prepared Hybrid VM database foundation using its reachable IP address. Verify stored quiz data remains available after application Pods are deleted.

**Database distinction:** Stage 3 uses a separate in-cluster PostgreSQL workload and internal Service. Stage 4 uses the separate Hybrid VM database foundation instead.

## Application components and configuration

- Web application: Flask application factory `app:create_app()`, server-rendered Jinja templates, CSS, and vanilla JavaScript for Academy filtering.
- Data store: PostgreSQL, accessed through `DATABASE_URL`.
- Content initialization: versioned JSON under `content/` imported by `scripts/import_awareness_content.py`.
- Runtime secrets: `SECRET_KEY` and database credentials are supplied through protected environment/Secret configuration, never committed to Git.

## Network and trust boundaries

- Stage 1: local application routes communicate with PostgreSQL; no VM, Ubuntu or Nginx deployment is included.
- Stage 2: Flask and PostgreSQL communicate on the shared Docker network; database volume persists data.
- Stage 3: Flask Pods communicate with PostgreSQL through an internal Kubernetes Service.
- Stage 4: Kubernetes-hosted Flask communicates across the VM/cluster network boundary to PostgreSQL on the Hybrid VM database foundation. Restrict access to the required source path and database port.

## Decision and change control

Record material architecture decisions in `adr/`. Update diagrams when implementation changes. Do not label a target topology as deployed without stage evidence.
