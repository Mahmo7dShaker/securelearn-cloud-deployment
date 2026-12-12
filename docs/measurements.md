# Evaluation Measurements and Deployment Comparison

## Source and scope

The latest SecureLearn proposal defines five comparison dimensions. This document operationalizes those dimensions without substituting unrelated performance benchmarks:

1. Service start-up time.
2. Disk space used.
3. Idle memory consumption.
4. Behaviour when the application is stopped.
5. Effort required to run four copies of the application.

No actual deployment measurements are currently asserted. Values remain Not measured until collected from real environments.

## Measurement protocol

For every observation, record:
- Deployment model and stage.
- Date/time and operator.
- Host hardware and OS.
- Guest VM, Docker Engine, or Minikube/Kubernetes version as applicable.
- Application source revision and image tag/digest.
- Exact command/action and start/end event definitions.
- Warm-up or idle stabilization period.
- Number of repetitions and raw values.
- Measurement boundary and units.
- Errors, environmental limitations, and deviations.
- Evidence file path.

Use the same host machine and application revision where possible. Explain differences that cannot be controlled. Preserve raw observations; do not report assumed or fabricated values.

## MEAS-01 — Service start-up time

Measure elapsed time from the documented start action until the application is ready to serve a successful health request. Record command, timestamps, readiness probe/request, repetitions, and each raw duration. Do not mix VM boot time with application process start-up unless separately labelled.

Evidence: evidence/measurements/startup-times.csv

## MEAS-02 — Disk space used

Record actual used disk space attributable to each deployment model. State whether the observation includes VM virtual disk usage, Docker image/container layers and volumes, or Minikube node/cluster storage. Do not compare different measurement boundaries as if equivalent.

Evidence: evidence/measurements/disk-usage.csv

## MEAS-03 — Idle memory consumption

Measure memory after the deployment has reached readiness and remained idle for a documented, consistent stabilization period. Record both the measured layer and tool: host process, guest VM, container, or Kubernetes node/Pod. Do not add incomparable layers into a single figure.

Evidence: evidence/measurements/idle-memory.csv

## MEAS-04 — Behaviour when the application is stopped

For each model, stop the application workload using its normal operational mechanism. Record:
- Exact stop action/command.
- Whether the endpoint becomes unavailable or reports unhealthy.
- What happens to the database and stored quiz results.
- Recovery/start action and time to readiness.
- Whether the application returns without data loss.

Keep application-stop behaviour distinct from stopping the database or powering off the VM. Those are separate fault scenarios and should only be added if explicitly approved.

Evidence: evidence/measurements/stop-behaviour.md

## MEAS-05 — Effort required to run four copies of the application

For each deployment model, record the exact steps and commands required to run four application copies, the time spent by the operator, manual configuration steps, and any limitations. Record whether the four copies are four application processes, containers, or Pods; state the unit clearly. For Kubernetes, separately preserve the required two-to-four replica demonstration.

Evidence: evidence/measurements/four-copies-effort.csv

## Raw data templates

Create the CSV files only when collecting real data. Suggested columns:

- startup-times.csv: model, revision, environment, repetition, start_timestamp, ready_timestamp, duration_seconds, command, evidence.
- disk-usage.csv: model, revision, environment, measurement_boundary, used_bytes, tool, command, evidence.
- idle-memory.csv: model, revision, environment, measurement_boundary, idle_period_seconds, memory_bytes, tool, evidence.
- four-copies-effort.csv: model, revision, environment, copy_unit, commands, manual_steps, elapsed_seconds, operator, constraints, evidence.

## Current status

- VM: Not measured.
- Docker: Not measured.
- Kubernetes: Not measured.
- Hybrid: Not measured.
- Cross-model comparison: Pending completion of the four deployment stages.
