# SecureLearn — Backup Video Script (about 3 minutes)

> Record only after checking the live deployment state. Hybrid persistence has passed in HYB-07; the video must show the current environment and avoid exposing credentials.

**0:00–0:25 — Introduction**

Show SecureLearn homepage and briefly explain that the project deploys the same Flask learning service under four cloud deployment models.

**0:25–0:55 — VM**

Show the Ubuntu VM and open the application from the host browser through Nginx. Open the health endpoint without exposing credentials.

**0:55–1:25 — Containers**

Show Docker Compose status with the Flask and PostgreSQL containers. Show health and the named data volume.

**1:25–2:05 — Kubernetes**

Show the Minikube cluster and two Flask replicas. Scale from two to four replicas and show four Ready Pods. Delete one Pod and show Kubernetes replacing it.

**2:05–2:40 — Hybrid**

Show the two Flask Pods in Kubernetes and PostgreSQL running on the Ubuntu VM. Submit a quiz, capture its result identifier, delete both application Pods, wait for replacement Pods to become Ready, and retrieve the same result.

**2:40–3:00 — Conclusion**

Show the current measurement table and state the main observed trade-offs. Clearly label non-comparable timings and unmeasured values; do not present provisional observations as a controlled benchmark.

## Recording checklist

- All four models shown in operation.
- Hybrid data persistence shown after application Pod deletion.
- No secrets or personal data visible.
- Video approximately three minutes, readable terminal font and browser zoom.
- Save the final recording under `evidence/submission/` and link it from the repository README.
