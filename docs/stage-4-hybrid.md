# Stage 4 — Hybrid Deployment

This file is retained as a compatibility entry point. The authoritative Stage 4 plan, source implementation, evidence map and current Linux integration status are maintained in [stages/stage-4-hybrid.md](stages/stage-4-hybrid.md).

The source Stage 4 implementation uses the Stage 2 Flask image in a two-replica Kubernetes Deployment and PostgreSQL on the Stage 1 Ubuntu VM. It does not create a replacement database. Historical evidence from 2026-12-18 is retained under `evidence/stage-4-hybrid/` and records VM address `192.168.65.128` with PostgreSQL 18.7. The current Linux VM is separately observed at `192.168.73.128` with PostgreSQL 18.6; current integration remains blocked because PostgreSQL listens on loopback only.
