# SecureLearn Architecture

## Architecture status

Application development is a separate application-only workstream. The VM workstream below is a deployment target, not part of application delivery.

Application development is a separate application-only workstream. The VM workstream below is a deployment target, not part of application delivery.

The application architecture below reflects the current Flask/PostgreSQL implementation. Deployment topologies are target designs derived from the latest proposal unless stage-specific evidence proves deployment. Placeholder manifests are not evidence of a running environment.

## Current application context

```mermaid
flowchart LR
    User[Browser user] --> App[SecureLearn Flask application]
    App --> DB[(PostgreSQL)]
```

## Stage 1 — Virtual Machine deployment target

Host browser → Nginx on Ubuntu Server VM → Gunicorn/Flask on loopback → PostgreSQL on the same VM (selected project topology). The proposal permits PostgreSQL on the same VM or a second VM; this project selects the same VM.

## Stage 2 — Docker target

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

## Stage 3 — Kubernetes target

```mermaid
flowchart TB
    User[Browser / local test client] --> Access[Minikube Service access]
    Access --> FlaskSvc[Kubernetes Service: Flask]
    FlaskSvc --> FlaskDeploy[Flask Deployment: 2 replicas]
    FlaskDeploy --> DBService[PostgreSQL internal Service]
    DBService --> DBWorkload[Separate PostgreSQL in-cluster workload]
```

Use Minikube. Flask runs as a Deployment with two replicas behind a Kubernetes Service. PostgreSQL is a separate in-cluster workload exposed through an internal Service so both components communicate within the cluster. Demonstrate Pod replacement after deletion and scale the Flask Deployment from two to four replicas with one command. Kubernetes YAML files are maintained in the shared repository.

## Stage 4 — Hybrid target

```mermaid
flowchart TB
    User[Browser / test client] --> FlaskSvc[Kubernetes Flask Service]
    FlaskSvc --> FlaskPods[Flask Deployment on Stage 3 cluster]
    FlaskPods -->|VM reachable IP / PostgreSQL| VMDB[(PostgreSQL on Stage 1 Ubuntu VM)]
```

The containerized Flask application runs as a Deployment on the Stage 3 Kubernetes cluster and connects to PostgreSQL on the Ubuntu VM prepared in Stage 1 using the VM's reachable IP address. Verify stored quiz data remains available after application Pods are deleted.

**Database distinction:** Stage 3 uses a separate in-cluster PostgreSQL workload and internal Service. Stage 4 switches the Flask database endpoint to PostgreSQL on the Stage 1 VM. Do not describe the Stage 3 in-cluster database as the Stage 4 database.

## Application components and configuration

- Web application: Flask application factory app:create_app(), server-rendered Jinja templates, CSS, and vanilla JavaScript for Academy filtering.
- Data store: PostgreSQL, accessed through DATABASE_URL.
- Content initialization: versioned JSON under content/ imported by scripts/import_awareness_content.py.
- Runtime secrets: SECRET_KEY and database credentials are supplied through protected environment/Secret configuration, never committed to Git.

## Network and trust boundaries

- Stage 1: host browser to Nginx; Nginx to Gunicorn/Flask on loopback; Flask to local PostgreSQL.
- Stage 2: Flask and PostgreSQL communicate on the shared Docker network; database volume persists data.
- Stage 3: Flask Pods communicate with PostgreSQL through an internal Kubernetes Service.
- Stage 4: Kubernetes-hosted Flask communicates across the VM/cluster network boundary to PostgreSQL on the Stage 1 VM. Restrict access to the required source path and database port.

## Decision and change control

Record material architecture decisions in adr/. Update diagrams when implementation changes. Do not label a target topology as deployed without stage evidence.
