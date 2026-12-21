# SecureLearn — Final Demonstration (10 minutes)

> Draft outline. All four deployment models have runtime evidence; present measurement gaps honestly and do not describe the current observations as a fully controlled benchmark.

| Time | Slide / segment | Content |
|---|---|---|
| 0:00–1:00 | Problem and users | Cybersecurity awareness learning platform; learners, administrators, courses, quizzes and progress tracking. |
| 1:00–3:00 | Architecture | One diagram covering VM, Docker, Kubernetes and Hybrid. Explain component placement and data persistence. |
| 3:00–4:00 | VM and Containers | Host-browser access through Nginx; two-container Compose topology and named PostgreSQL volume. |
| 4:00–6:00 | Kubernetes | Minikube, two replicas, Service, live scaling from two to four. |
| 6:00–7:00 | Self-healing | Delete a selected Pod and show replacement and continued service availability. |
| 7:00–8:00 | Hybrid | Show Kubernetes Flask Pods connecting to PostgreSQL on the VM. Submit a new quiz, delete both application Pods, and retrieve the same result after replacement. HYB-07 records this test as passed. |
| 8:00–10:00 | Results and conclusion | Present the current four-model measurements with their boundaries and limitations. Explicitly distinguish cold build time from scale time and mark unmeasured cells pending. |

## Presenter allocation

Assign each segment to a real team member. Every member must be prepared to explain the full architecture and answer questions. Fill names only after confirming the team roster and role assignments.

## Live-demo safety

- Use synthetic demo accounts and data only.
- Do not display `.env`, Kubernetes Secret values, database URLs, tokens or password files.
- Keep the baseline at two replicas before the demo; scale to four with one command.
- Capture the result ID without exposing user credentials, delete both Hybrid Flask Pods, wait for both replacements, and retrieve the same result.
- Keep the backup video ready in case live connectivity fails.
