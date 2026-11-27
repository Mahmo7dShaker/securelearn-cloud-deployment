# SecureLearn – Cloud Deployment Project

**Course:** CET 322 – Introduction to Cloud Computing  
**Academic Year:** 2026/2027  
**University:** Elsewedy University of Technology (SUTech)

## Overview
SecureLearn is a cybersecurity-awareness quiz platform. It organizes introductory awareness content into categories and provides multiple-choice and scenario-based questions, automatic scoring out of 100, educational feedback, and basic quiz-result tracking.

## Project Objective
Deploy and evaluate the same two-component service (Flask application and PostgreSQL datastore) using four deployment models:
1. Virtual Machine
2. Docker Containers
3. Kubernetes
4. Hybrid Deployment

## Technology Stack
Python, Flask, PostgreSQL, Nginx, Docker, Kubernetes, Minikube, Ubuntu Server and VirtualBox.

## Repository Structure
- `app/` – Flask application source.
- `database/` – PostgreSQL schema and synthetic seed data.
- `deployment/vm/` – Stage 1 VM setup.
- `deployment/docker/` – Stage 2 container configuration.
- `deployment/kubernetes/` – Stage 3 Kubernetes manifests.
- `deployment/hybrid/` – Stage 4 hybrid configuration and architecture.
- `docs/` – scope, architecture, implementation plan, handoffs, testing and measurements.
- `evidence/` – stage-specific screenshots, logs and test evidence.

## Scope Boundaries
This is an educational awareness and quiz platform, not an operational threat-intelligence or SOC monitoring system. See [`docs/project-scope.md`](docs/project-scope.md).

## Getting Started
Application setup instructions will be added after the Application Developer completes the initial runnable version. Copy `.env.example` to `.env` and set local values; never commit `.env` or real credentials.

## Deployment Stages
See [`docs/implementation-plan.md`](docs/implementation-plan.md) and the stage-specific folders under `deployment/`.
