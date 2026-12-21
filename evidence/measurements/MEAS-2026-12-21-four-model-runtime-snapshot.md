# MEAS-2026-12-21 — Four-Model Runtime Snapshot

**Date:** 2026-12-21 08:11 EET
**Host:** Ubuntu Linux VM
**Scope:** Read-only snapshot. No workloads were stopped, scaled, restarted, rebuilt, or modified.

## VM

| Metric | Observation | Method / limitation |
|---|---:|---|
| Root filesystem | 31,524,319,232 bytes total; 24,040,828,928 used; 5,963,730,944 available (81%) | df -B1 / |
| Project working tree | 76,140,652 bytes (~72.6 MiB) | du -sb .; not total VM footprint |
| systemd app service memory | 18,718,720 bytes (~17.9 MiB) in a subsequent cgroup recheck | systemctl MemoryCurrent, service cgroup |
| Services | securelearn, nginx, postgresql active | systemctl is-active |
| Health request | HTTP 200, app ok, DB connected, 0.819162 s | Request latency, not startup time |

The read-only snapshot itself did not measure VM start/stop timing. A later controlled follow-up is recorded in MEAS-2026-12-21-vm-controlled-follow-up.md: one four-worker time-to-first-health observation (0.066 s) and one systemd Stop/Start-to-healthy observation (0.860 s). A full VM reboot test remains unmeasured.

## Containers

| Metric | Observation | Method / limitation |
|---|---:|---|
| SecureLearn app image | 51,172,330 bytes (~48.8 MiB) | docker image inspect Size |
| PostgreSQL 17 image | 120,156,161 bytes (~114.6 MiB) | docker image inspect Size |
| Current app/DB containers | None outside Minikube | docker ps showed only Minikube |
| Historical app memory | 48.51 MiB | docker stats snapshot, 2026-12-20 |
| Historical PostgreSQL memory | 55 MiB | docker stats snapshot, 2026-12-20 |
| Historical cold build + DB startup + readiness | 24.926 s | Isolated Compose first build; not warm start |

Historical app-container stop/recovery passed. A new Compose start was not run in this read-only snapshot.

## Kubernetes — Stage 3

| Metric | Observation | Method / limitation |
|---|---:|---|
| Flask replicas | 2/2 Ready | kubectl |
| Flask Pod memory A | 99,610,624 bytes (~95.0 MiB) | cgroup memory.current |
| Flask Pod memory B | 87,625,728 bytes (~83.6 MiB) | cgroup memory.current |
| PostgreSQL Pod memory | 50,073,600 bytes (~47.8 MiB) | cgroup memory.current |
| Historical scale 2→4 | 7.988 s | Deployment reached 4 Ready replicas |
| Historical stop/recovery | Scale to 0 made endpoint unavailable; scale to 2 restored HTTP 200 | App tier only |

## Hybrid — Stage 4

| Metric | Observation | Method / limitation |
|---|---:|---|
| Flask replicas | 2/2 Ready | securelearn-hybrid |
| Hybrid Pod memory A | 93,040,640 bytes (~88.7 MiB) | cgroup memory.current |
| Hybrid Pod memory B | 89,333,760 bytes (~85.2 MiB) | cgroup memory.current |
| App image | securelearn-web:stage2 | Shared Minikube image layers |
| PostgreSQL database | 10 MB | Logical DB size, not VM disk use |
| Historical scale 2→4 | 12.527 s | Deployment reached 4 Ready replicas |
| Health request | HTTP 200, app ok, DB connected, 0.027179 s | Request latency, not startup time |
| New quiz persistence | Result ID 3 survived both app Pods being deleted and recreated | HYB-07, 2026-12-21 |

## Comparability and gaps

- Docker's 24.926 s includes a cold image build and DB readiness. Kubernetes 7.988 s and Hybrid 12.527 s are scale 2→4 timings. These are different operations and must not be ranked as equivalent startup times.
- VM root filesystem, repository size, Docker image metadata, and PostgreSQL logical DB size are different storage boundaries.
- Memory observations are from different dates and different cgroup/container boundaries; idle periods were not fully normalized.
- Docker and Kubernetes have historical controlled app-stop/recovery tests. Hybrid has a successful Pod-recreation persistence test and a separate app-tier recovery timing. VM systemd Stop/Start-to-healthy was measured once at 0.860 s in the later controlled follow-up; a full VM reboot remains unmeasured.
- Existing scale timings do not measure human effort to run four copies. VM and Compose do not yet have a documented comparable four-copy procedure.

## Required controlled follow-up

Use the same app revision, host resources, readiness criterion, and at least three repetitions per operation. Record start and ready timestamps separately. Measure memory after the same idle interval and use a defined disk boundary. For stop/recovery, stop only the app tier, poll the same health URL, and verify data. For four-copy effort, define four independent app instances, record every operator action and elapsed operator time, and verify all four ready. Do not stop VM PostgreSQL or modify Stage 3/4 data.

**Result:** Current snapshot captured. The later VM follow-up adds one successful systemd Stop/Start-to-healthy observation (0.860 s) and one temporary four-worker time-to-first-health observation (0.066 s). The four models are deployed and runtime states verified, but a complete apples-to-apples benchmark is not yet complete. Unmeasured cells remain pending.


## Controlled scale and stop/recovery tests — 2026-12-21

The following tests were executed after the read-only snapshot. They affected only application replica counts; neither PostgreSQL workload nor database data was stopped or modified.

| Model | Test | Result |
|---|---|---|
| Kubernetes | Scale Stage 3 Flask Deployment 2→4 | 4 Ready in 19.283 s; restored to 2 Ready |
| Hybrid | Scale Stage 4 Flask Deployment 2→4 | 4 Ready in 13.005 s; restored to 2 Ready |
| Hybrid | Scale application 2→0 | Both Pods deleted; NodePort health returned HTTP 000 (unavailable) |
| Hybrid | Recover application 0→2 | Two replacement Pods Ready in 12.812 s; NodePort returned HTTP 200 with app ok and DB connected |
| Hybrid | Persistence after recovery | PostgreSQL result ID 3 still returned with status submitted |

These are elapsed deployment-operation timings on this specific VM/Minikube state, not generalized performance benchmarks. They represent the elapsed time from the scale command to Deployment readiness. The Hybrid stop/recovery test verifies application-tier recovery only; the VM PostgreSQL database remained running throughout. The Stage 3 and Hybrid 2→4 timings should be repeated under identical conditions before drawing comparative conclusions.


## Docker four-copy run — 2026-12-21

A temporary Compose project was created outside the repository using the existing Stage 2 application image and PostgreSQL 17. A newly generated disposable database credential set and isolated temporary database volume were used. The committed Compose file, live VM database, Stage 3 namespace, and Stage 4 namespace were not modified.

- One Compose command requested four application replicas and waited for health.
- Four application containers reached healthy in **25.735 seconds** (image already present; fresh disposable database initialization and app migrations/readiness included).
- All four containers independently returned application ok and database connected from inside the container.
- Idle memory snapshots: 49.26 MiB, 48.51 MiB, 50.68 MiB, and 48.36 MiB for the four app containers; temporary PostgreSQL container 32.73 MiB.
- The temporary Compose project, containers, network, and database volume were removed. The generated environment file was removed. Cleanup completed successfully.

This is a command-to-ready timing for four Compose app replicas with an already-present image and a fresh temporary database. It is not equivalent to Kubernetes scale 2→4, because DB initialization and migrations were included. It is useful as an operational procedure observation, not a controlled performance ranking.

## VM controlled follow-up — 2026-12-21

See MEAS-2026-12-21-vm-controlled-follow-up.md for the full procedure, PIDs, cleanup and limitations. In brief: a transient systemd unit loaded the protected service environment and started one Gunicorn master with four workers on port 5001; the first successful health response arrived 0.066 s after the timer start, with HTTP 200 and database connected. A separate persistent-service Stop/Start check returned the first healthy response in 0.860 s. The VM service was active afterward and port 5001 was free. These are single observations, not repeated benchmark results. Four Gunicorn workers are not four independent application deployments; the VM four-independent-copy/operator-effort requirement remains unmeasured. A full VM reboot test remains unmeasured.

## Docker image-size metric discrepancy

The Docker CLI image listing reported 210 MB for securelearn-web:stage2 and 439 MB for postgres:17-alpine. The image-inspect metadata field returned 51,172,330 and 120,156,161 bytes respectively, while Minikube containerd listed the app content size at approximately 51.2 MB. These values are not consistent representations of the same disk metric. Use the Docker CLI image-list size for Docker's displayed image footprint, retain the containerd content size for the Minikube observation, and do not compare them as an image-size trend. The Stage 2 acceptance record separately reports 208,893,322 bytes for the accepted application image.
