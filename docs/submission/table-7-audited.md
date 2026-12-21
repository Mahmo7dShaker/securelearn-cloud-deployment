# Table 7 — Four-Model Comparison (Audited)
**Audit cut-off:** 2026-12-21 EET (including controlled VM follow-up)
**Interpretation rule:** Observations are reported with their measurement boundaries. "Not measured" is intentional. Timing values from different operations are not directly comparable.

| Measure | VM | Containers | Kubernetes | Hybrid |
|---|---|---|---|---|
| **Time to start the service** | One temporary four-worker Gunicorn launch reached first healthy response in **0.066 s**; not a cold VM boot or repeated persistent-service startup benchmark. | **24.926 s** cold first build + DB startup + app readiness. Not a warm start-only value. | Not measured. **19.283 s** is scale 2→4, not startup. | Not measured. **13.005 s** is scale 2→4, not startup. |
| **Disk space used** | Root FS: **30 GiB total, 22.39 GiB used (81%)**; repository: **72.68 MiB**. | Docker CLI image-list: app **210 MB**, PostgreSQL **439 MB**. Image footprint, not live container writable-layer use. | Shared Minikube node/image storage; per-model allocation not isolated. | Shared Minikube app image; PostgreSQL logical DB **10 MB** (not VM disk usage). |
| **Memory used when idle** | systemd service cgroup: **17.53 MiB** (18,382,848 B; 2026-12-21 08:28). | Four app containers: **48.36–50.68 MiB each**; temporary DB: **32.73 MiB**. | Two Flask Pods: **95.41 MiB** and **83.47 MiB** (latest cgroup snapshot). | Two Flask Pods: **84.07 MiB** and **83.07 MiB** (latest cgroup snapshot). |
| **Behaviour when the application is stopped** | One systemd Stop/Start-to-healthy observation: **0.860 s**; HTTP 200 and database connected. Full VM reboot not tested. | App stop → HTTP **000**; app start → HTTP **200**. Data-volume persistence separately passed. | Scale app 2→0 → HTTP **000**; restore 0→2 → HTTP **200**. Pod replacement also passed. | Scale app 2→0 → HTTP **000**; restore 0→2 → **12.812 s**, HTTP **200**, DB connected; result ID **3** persisted. |
| **Effort to run four copies** | Four Gunicorn workers were started in one application instance; this is **not** four independent application copies. Independent-copy/operator effort remains not measured. | One Compose operation; four app replicas healthy in **25.735 s** (fresh disposable DB initialization + migrations + readiness; image already present). | One scale command; 4/4 Ready in **19.283 s** from 2 replicas. | One scale command; 4/4 Ready in **13.005 s** from 2 replicas. |

## Notes required when presenting Table 7
1. The 24.926 s Docker value is cold build + database startup + readiness; 19.283 s Kubernetes and 13.005 s Hybrid are scale 2→4. They are not comparable startup times.
2. The four-copy row reports observed command-to-ready procedures, not a standardized human-effort score. Docker starts four copies from a one-copy/empty-stack setup with a fresh database; Kubernetes and Hybrid scale from two to four. VM's four Gunicorn workers are not four independent application copies. Do not rank these values.
3. Disk boundaries differ. VM root filesystem and repository size, Docker image-list footprint, Minikube shared storage, and PostgreSQL logical DB size are not the same metric. No four-way disk ranking is valid.
4. Memory values are point-in-time readings, not repeated under a common stabilization protocol. Values are shown as component-level observations, not proof of a memory winner.
5. VM service Stop/Start-to-healthy was measured once at 0.860 s; a temporary four-worker launch reached first healthy response in 0.066 s. These are single observations, not repeated benchmarks. Full VM reboot remains unmeasured.
6. Stage 4 persistence is proven for application-Pod deletion/recreation while PostgreSQL stayed running; it is not a database-server or VM-failure test.
