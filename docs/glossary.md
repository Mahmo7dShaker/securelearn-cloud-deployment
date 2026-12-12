# Glossary

- **Application handoff:** Transfer of an immutable application revision, runtime contract, setup instructions, test evidence and known issues to a receiving workstream.
- **Docker Compose:** Tool for defining and running related Docker containers from a Compose configuration.
- **Hybrid deployment:** Stage 4 target in which the Flask application runs in Kubernetes and connects to PostgreSQL on a separate Ubuntu VM database foundation.
- **Kubernetes Deployment:** Controller that manages a desired number of application Pod replicas.
- **Minikube:** Local Kubernetes environment used for the Stage 3 target.
- **PostgreSQL:** Relational database used by the SecureLearn application.
- **VM database foundation:** Separate Ubuntu/PostgreSQL infrastructure prerequisite for Stage 4 Hybrid; not Stage 1.
- **Stage 1:** Application-only implementation and verification. It excludes VM, Ubuntu and Nginx deployment.
