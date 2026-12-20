# Stage 3 — Kubernetes Deployment

**Runtime verification:** Minikube deployment tested on 2026-12-20. See `../../evidence/stage-3-kubernetes/` for captured command outputs. K8S-01 through K8S-08, K8S-10, K8S-11, and K8S-12 passed in the tested Minikube cluster. K8S-09 remains pending until the manifest changes are reviewed and committed in the shared repository.

## Resources

- `namespace.yaml`: namespace `securelearn`.
- `configmap.yaml`: non-sensitive application and database settings.
- `postgres.yaml`: PostgreSQL 17.12 Deployment, 2 GiB PVC (`postgres-pvc-v17`), and internal ClusterIP Service.
- `deployment.yaml`: Flask Deployment with two replicas, PostgreSQL readiness initContainer, startup/readiness/liveness probes, and non-root runtime.
- `service.yaml`: Flask NodePort Service on port 30080.
- `securelearn-secret`: generated at deployment time; values are never committed.
- `securelearn-db-init`: generated from the repository's current `database/schema.sql` and `database/seed.sql`.

## Prerequisites and cluster

The course Stage 3 criterion specifies **Minikube**. The tested cluster used the Minikube Docker driver, Kubernetes v1.37.0, two vCPUs and the existing 2 GiB profile.

```bash
minikube status
kubectl config current-context
kubectl get nodes -o wide
```

Confirm the context is `minikube` before applying resources. Do not apply these manifests to another cluster accidentally.

## Build and load the Flask image

Run from the repository root with Docker Engine and Minikube running:

```bash
docker build -f deployment/docker/Dockerfile -t securelearn-web:stage2 .
minikube image load securelearn-web:stage2
```

The image contract is port 5000, runtime UID 10001, and `GET /health`. The image applies the repository migration runner before starting Gunicorn.

## Create namespace and Secret

Generate fresh secret values. Do not use the sample values from the incoming handoff archive.

```bash
kubectl apply -f deployment/kubernetes/namespace.yaml
POSTGRES_PASSWORD="$(openssl rand -hex 32)"
SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_urlsafe(48))')"
kubectl -n securelearn create secret generic securelearn-secret \
  --from-literal=POSTGRES_PASSWORD="$POSTGRES_PASSWORD" \
  --from-literal=SECRET_KEY="$SECRET_KEY" \
  --dry-run=client -o yaml | kubectl apply -f -
unset POSTGRES_PASSWORD SECRET_KEY
```

Kubernetes Secret values are base64-encoded, not encrypted by that encoding alone. Restrict RBAC and enable Secret encryption for production use. This course deployment is not a production security certification.

## Create the database initialization ConfigMap

```bash
kubectl -n securelearn create configmap securelearn-db-init \
  --from-file=01-schema.sql=database/schema.sql \
  --from-file=02-seed.sql=database/seed.sql \
  --dry-run=client -o yaml | kubectl apply -f -
```

The official PostgreSQL image runs these files only when the data directory is empty. Updating the ConfigMap does not rerun SQL against an existing PVC. Use the application's migration workflow for subsequent schema changes.

## Apply the resources

```bash
kubectl apply -f deployment/kubernetes/configmap.yaml
kubectl apply -f deployment/kubernetes/postgres.yaml
kubectl apply -f deployment/kubernetes/deployment.yaml
kubectl apply -f deployment/kubernetes/service.yaml
kubectl -n securelearn rollout status deployment/postgres --timeout=180s
kubectl -n securelearn rollout status deployment/flask-app --timeout=240s
kubectl -n securelearn get pods,deployments,services,pvc -o wide
```

Flask Pods include an initContainer that waits for a successful SQL query through the PostgreSQL Service before the migration runner starts. The PostgreSQL Pod also has a root initContainer that prepares the mounted PGDATA directory with the PostgreSQL Alpine image ownership (UID/GID 70) before startup, and its readiness probe executes SELECT 1 rather than relying only on pg_isready. This was added after the PVC restart test exposed a file-ownership mismatch; the fix and repeat persistence test are recorded in K8S-10.

## Access and health check

For the Windows host browser in the current VM network, the user-level `securelearn-port-forward.service` starts automatically with the Ubuntu user session and restarts the forwarding process if it exits. Check it on the Linux VM:

```bash
systemctl --user status securelearn-port-forward.service
journalctl --user -u securelearn-port-forward.service -f
```

Then open `http://192.168.73.128:8080` on the Windows host. The unit stays active while the Ubuntu user session is running, including when VMware is minimized or the XFCE screen is locked. The direct Minikube NodePort address below is reachable from the Linux VM.

The tested Minikube NodePort was reachable at:

```bash
curl -i http://192.168.49.2:30080/health
```

Expected HTTP status is 200 and JSON body:

```json
{"application":"ok","database":"connected"}
```

Use the actual node IP reported by `kubectl get nodes -o wide` if it differs.

## Stage 3 acceptance tests

1. **K8S-01 — Minikube:** capture `minikube status`, current context, and node list.
2. **K8S-02 — Two Flask replicas:** desired, ready, and available must equal 2.
3. **K8S-03 — Flask Service:** verify NodePort selector/endpoints and HTTP 200 through Minikube.
4. **K8S-04 — PostgreSQL workload:** verify Deployment and Pod are Ready.
5. **K8S-05 — Internal DB Service:** verify `postgres-service` is ClusterIP with a ready endpoint.
6. **K8S-06 — Database workflow:** verify `/health` and complete a quiz submission; query `quiz_results` and `result_answers` to confirm persistence.
7. **K8S-07 — Self-healing:** delete one Flask Pod, wait for the replacement, and verify two Ready replicas.
8. **K8S-08 — Scaling:** scale to four, verify four Ready replicas, then restore two.
9. **K8S-09 — Repository:** commit/review the manifests and record the exact revision. This remains pending until the shared revision contains the changes.

Evidence is stored under `evidence/stage-3-kubernetes/`, including K8S-11 PostgreSQL version alignment and K8S-12 application integration checks. Redact Secret values; never record the Secret contents.

## Persistence test and limitations

- PostgreSQL PVC is 2 GiB, RWO, using Minikube's default `standard` storage class.
- A temporary marker was verified after recreating both Flask Pods and after recreating the PostgreSQL Pod with the same PVC; the marker was then removed.
- PostgreSQL is a single replica. This is a course deployment, not a highly available database.
- No Ingress/TLS, NetworkPolicy, autoscaling, automated backup, or production-grade Secret encryption is configured.
- Stage 4 Hybrid deployment is out of scope. This Stage 3 Flask Deployment uses the in-cluster `postgres-service`, not the Stage 1 VM database.
- Deleting namespace `securelearn` also deletes the PVC and database data. Do not delete it unless data loss is intended.

### Persistent Windows-host access through the Ubuntu VM

The Linux VM runs `securelearn-port-forward.service` as a user systemd unit. It starts with the user's default session target and automatically restarts `kubectl` if the port-forward process exits. The service is bound only to `192.168.73.128:8080`.

Useful commands inside Ubuntu:

```bash
systemctl --user status securelearn-port-forward.service
systemctl --user restart securelearn-port-forward.service
journalctl --user -u securelearn-port-forward.service -f
```

The unit remains active while the Ubuntu user session is running, including when VMware is minimized or the desktop is locked. It is not configured to survive a full user logout. The XFCE screen lock remains enabled; its idle activation is set to 30 minutes. Evidence: `evidence/stage-3-kubernetes/HOST-02-ubuntu-lock-and-port-forward-service.txt`.
### Concurrent browser handling

The Flask Deployment configures Gunicorn with the threaded worker class, two worker processes and four threads per process in each Pod. This prevents a single idle or incomplete browser connection from occupying the only synchronous worker. The tested runtime returned HTTP 200 for 20 concurrent requests from Ubuntu and 20 concurrent requests from Windows after rollout. Evidence: `evidence/stage-3-kubernetes/HOST-03-concurrent-browser-gunicorn.txt`.
