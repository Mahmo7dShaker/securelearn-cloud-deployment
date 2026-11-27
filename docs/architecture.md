# SecureLearn Architecture

## Components
1. **Flask application:** awareness categories, quiz delivery/submission, scoring, feedback, results and database access.
2. **PostgreSQL:** categories, questions/options, correct-answer metadata, explanations, attempts and results.

## Deployment models
- **Stage 1 – VM:** Host browser → Nginx on Ubuntu VM → Flask → PostgreSQL on the same VM.
- **Stage 2 – Containers:** Flask and PostgreSQL run as separate containers on one Docker network; PostgreSQL uses a named persistent volume.
- **Stage 3 – Kubernetes:** Flask Deployment with two replicas and a Service on Minikube; demonstrate self-healing and scaling to four replicas.
- **Stage 4 – Hybrid:** Flask image from Stage 2 runs as a Kubernetes Deployment and connects to PostgreSQL on the Stage 1 VM using the VM's reachable IP.

## Configuration
Use environment variables for database host, port, name, user and password. Never hardcode credentials. Keep real secrets out of Git.
