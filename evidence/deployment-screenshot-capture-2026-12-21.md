# Deployment screenshot evidence — 21 December 2026

Screenshots were captured from the live SecureLearn web application using Chrome headless on the Windows host. No screenshots were fabricated or edited.

## Captures

- Stage 1 — VM homepage: `evidence/stage-1-vm/screenshots/VM-01-homepage.png` — opened from `http://192.168.73.128/`.
- Stage 1 — VM login: `evidence/stage-1-vm/screenshots/VM-02-login.png` — opened from `http://192.168.73.128/login`.
- Stage 3 — Kubernetes homepage: `evidence/stage-3-kubernetes/screenshots/K8S-01-homepage.png` — opened through a temporary port-forward to the live `securelearn/flask-service` NodePort service.
- Stage 4 — Hybrid homepage: `evidence/stage-4-hybrid/screenshots/HYB-01-homepage.png` — opened through a temporary port-forward to the live `securelearn-hybrid/securelearn-web-svc` service.

## Capture-time verification

At capture time, Windows HTTP checks returned 200 for the VM homepage and health endpoint, the Stage 3 health endpoint, and the Hybrid health endpoint. The temporary Kubernetes port-forward processes were used only to expose the already-running services to the Windows browser for evidence capture; no deployment, database, or application configuration was changed.

The screenshots document the rendered application UI. Deployment state, replica counts, health/database connectivity, scaling and persistence remain supported by the dated command-output evidence in the corresponding stage folders and repair-session records.
