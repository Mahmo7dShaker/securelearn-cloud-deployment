# Stage 4 — Hybrid Architecture (SecureLearn)

## Topology Diagram

```mermaid
flowchart TB
    User["Host Browser / Test Client"] --> PF["kubectl port-forward or approved NodePort route"]
    PF --> SVC["Kubernetes Service\nsecurelearn-web-svc"]
    subgraph K8s["Minikube Cluster"]
        SVC --> P1["Flask Pod 1\nsecurelearn-web:stage2"]
        SVC --> P2["Flask Pod 2\nsecurelearn-web:stage2"]
    end
    subgraph VM["Authoritative Ubuntu VM — current Linux environment"]
        DB[("PostgreSQL 18.6\nsecurelearn_db :5432")]
    end
    P1 -->|"TCP 5432 via current VM IP 192.168.73.128"| DB
    P2 -->|"TCP 5432 via current VM IP 192.168.73.128"| DB
```

## Placement Rationale

- PostgreSQL remains on the Ubuntu VM so stateful data (`quiz_results`, accounts and courses) is independent of application Pod replacement.
- Flask uses the Stage 2 Docker image (`securelearn-web:stage2`) to retain the application artifact from the prior stage.
- Kubernetes runs two stateless replicas behind `securelearn-web-svc` for self-healing and scaling.
- No replacement or in-cluster PostgreSQL database is created for Stage 4.

## Runtime identity and evidence boundary

The source Stage 4 evidence captured on 2026-12-18 records VM address `192.168.65.128` and PostgreSQL 18.7. The currently connected Linux VM was independently observed on 2026-12-20 at `192.168.73.128` with PostgreSQL 18.6. Historical Stage 4 evidence is retained unchanged; the Linux deployment target uses the current VM address. These observations must not be conflated.

## Connectivity & Security

- Intended path: Minikube Flask Pods → current VM reachable IP `192.168.73.128:5432`.
- The current Linux VM PostgreSQL listener is loopback-only (`127.0.0.1:5432`). The TCP connection from Minikube to the VM database port was previously refused.
- Do not open PostgreSQL broadly. Before deployment, confirm the actual Pod source address, configure the listener only on loopback plus the VM interface, and add a narrowly scoped SCRAM rule and firewall allowance for the measured source.
- Database credentials and `SECRET_KEY` must remain in Kubernetes Secret `securelearn-secrets`, never in YAML literals or Git.

## Historical Persistence Evidence (HYB-04)

The source evidence dated 2026-12-18 records eight completed quiz results, deletion and replacement of two `securelearn-web` Pods, HTTP 200/database-connected health after recreation, and `total_results = 8` in PostgreSQL. See `evidence/stage-4-hybrid/HYB-04-pod-recreation-persistence.txt`. This is historical source evidence, not a new test against the current Linux VM address.
