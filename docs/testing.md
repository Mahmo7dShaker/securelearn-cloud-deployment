# Testing Strategy

Use the same functional test cases across deployment models.

## Minimum functional checks
- Application health endpoint responds successfully.
- Awareness categories and quiz questions load.
- A valid answer submission is scored out of 100.
- Correct/incorrect feedback includes the correct answer and explanation.
- Results summary shows score, correct count and incorrect count.
- Quiz attempt is persisted and can be retrieved.
- Invalid or incomplete submissions are handled safely.

## Deployment checks
- Stage 1: open through Nginx from the host browser; Flask connects to PostgreSQL.
- Stage 2: app and database are separate containers on the same Docker network; data survives container restart.
- Stage 3: two replicas behind a Service; deleted Pod is replaced; scale from two to four with one command.
- Stage 4: Kubernetes app reads/writes to Stage 1 VM database; data remains after app Pods are deleted/recreated.

Store commands, expected results and screenshots/logs under the corresponding `evidence/stage-*` directory.
