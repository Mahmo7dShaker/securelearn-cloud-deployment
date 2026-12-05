# Glossary

- Virtual Machine (VM): A software-defined computer running its own operating system on a hypervisor.
- Hypervisor: Software that creates and manages virtual machines.
- Reverse Proxy: A server that receives client requests and forwards them to an application server; Nginx is the planned Stage 1 entry point.
- Gunicorn: A Python WSGI HTTP server used to run the Flask application in the planned Linux deployment.
- Container: An isolated process environment packaged with its application dependencies.
- Container Image: A versioned, immutable template used to create containers.
- Docker Compose: A tool for defining and running multi-container applications.
- Persistent Volume: Storage whose lifecycle is independent of a container or Pod.
- Kubernetes Pod: The smallest deployable Kubernetes workload unit, containing one or more containers.
- Deployment: A Kubernetes resource that manages replicated Pods and rollout state.
- Service: A stable network endpoint for reaching a set of Kubernetes Pods.
- Ingress: A Kubernetes API resource for HTTP(S) routing into a cluster, when an Ingress controller is installed.
- RBAC: Role-Based Access Control; authorization based on assigned roles and permissions.
- Hybrid Deployment: A topology in which application and data components run across different infrastructure environments.
- Evidence: A reproducible record such as command output, logs, screenshots, test reports, or accepted artifacts supporting a project claim.
- Acceptance Gate: A defined set of conditions that must be verified before a stage is marked accepted.
