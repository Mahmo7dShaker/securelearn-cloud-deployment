# MEAS-2026-12-21 — VM Controlled Service Follow-up

**Date:** 2026-12-21 (EET), approximately 08:29–08:36
**Environment:** Authoritative Ubuntu Linux VM; repository /home/mahmoudshaker/SecureLearn
**Scope:** One four-worker Gunicorn launch and one systemd Stop/Start recovery check. PostgreSQL remained running. No schema or database records were modified.

## Four-worker Gunicorn launch

The first manual launch returned HTTP 503 because it did not load DATABASE_URL from the protected systemd environment file. The error log explicitly reported that DATABASE_URL was not configured. That attempt and its 91.814-second elapsed loop are invalid and excluded.

The corrected test used a transient systemd unit with the same service user, group, working directory, and protected environment-file path as securelearn.service. No environment values or credentials were copied or displayed.

- Unit: securelearn-4w-test.service
- Bind address: 127.0.0.1:5001
- Gunicorn: one master and four sync workers
- Master PID: 265140
- Worker PIDs: 265141, 265142, 265143, 265144
- Time from the test START timestamp (taken immediately after systemd-run returned) to first successful /health response: **0.066 s**
- Health: HTTP 200; application=ok; database=connected

**Interpretation:** 0.066 s is one observed time-to-first-healthy-response for a temporary Gunicorn process configured with four workers. It is not a cold VM boot time, not a repeated benchmark, and not a measurement of four independent application deployments. Four Gunicorn workers in one application instance must not be treated as the four-independent-copies operator-effort result.

## Persistent VM service Stop/Start

A separate controlled check stopped and started securelearn.service while leaving PostgreSQL running.

- Service confirmed inactive after Stop.
- Start issued immediately after Stop.
- Polling http://127.0.0.1:5000/health continued until the first successful response.
- Measured elapsed time from before Stop to first successful health response: **0.860 s** (single run).
- Health: HTTP 200; application=ok; database=connected.
- Final service state: active.
- Final process tree: master PID 263573; worker PIDs 263595 and 263596.

**Interpretation:** 0.860 s is one observed systemd Stop/Start-to-healthy recovery interval. It is not a full VM reboot test and has not been repeated three times.

## Cleanup and final state

The temporary four-worker unit was stopped. Final checks confirmed:
- securelearn-4w-test: inactive
- TCP port 5001: free
- securelearn.service: active on port 5000
- Original service health: HTTP 200, application ok, database connected
- Original service master and two workers remained present

No secrets, environment-file contents, temporary credentials, or database records are included.

## Measurement status

- VM app service Stop/Start recovery: **measured once; passed**.
- VM temporary four-worker time-to-first-health: **measured once; passed**.
- Full VM reboot/recovery: **not measured**.
- Four independent VM application copies and standardized operator effort: **not measured**.
- Cross-model apples-to-apples benchmark: **still partial**.
