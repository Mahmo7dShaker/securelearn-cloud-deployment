# SecureLearn Architecture

## Application layers

1. **Presentation:** Jinja templates, CSS, and vanilla JavaScript.
2. **HTTP layer:** Flask blueprints for authentication, learner workflows, and administration.
3. **Application logic:** course progress, quiz delivery, scoring, question management, notifications, activity, and backups.
4. **Persistence:** PostgreSQL accessed through psycopg 3.
5. **Runtime:** Gunicorn serves the Flask application.

## Learning model

- A course is represented by an active category.
- A course contains published lessons and quizzes.
- Lesson completion is recorded per learner.
- Quiz attempts and answer snapshots are retained.
- A quiz contributes to course progress only after a passing attempt.
- Course progress is the number of completed required items divided by the total published required items.

## Deployment configurations

- **Docker:** Flask/Gunicorn and PostgreSQL run as separate containers. PostgreSQL data is stored in a named volume.
- **VM:** VM and reverse-proxy configuration is maintained under `deployment/vm/`.
- **Kubernetes:** manifests are maintained under `deployment/kubernetes/`.
- **Hybrid:** hybrid deployment references are maintained under `deployment/hybrid/`.

These configurations describe deployment targets. Treat a target as deployed or accepted only when current runtime evidence supports that status.

## Configuration and security

The application receives its database URL and signing key through environment variables. Keep real credentials outside source control. The Docker profile binds the application to localhost by default; public deployment requires HTTPS and an appropriately configured reverse proxy.
