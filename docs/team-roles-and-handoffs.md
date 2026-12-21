# Team Roles and Handoff Responsibilities

## Team Lead
Coordinates repository, schedule, task ownership, handoff acceptance, blockers, checkpoints and teaching-assistant communication.

## Application Developer
Builds the single Flask application, awareness content, question categories, scoring, feedback, results, PostgreSQL schema/seed data, environment contract and local tests. Hands the runnable application package to VM and Container Engineers.

## VM Engineer
Prepares Ubuntu, networking, PostgreSQL and Nginx in parallel; deploys the application after receiving the Application Developer handoff. Supplies VM IP/database/network details for Hybrid.

## Container Engineer
Prepares Docker tooling and draft configuration in parallel; builds and tests the final application image after receiving the application handoff. Hands the exact tested image tag and runtime contract to Kubernetes Engineer.

## Kubernetes Engineer
Prepares Minikube and YAML templates in parallel; deploys the tested image after receiving the Container Engineer handoff. Demonstrates replicas, Service, self-healing and scaling.

## Integration & Measurement Lead
Prepares test matrix and measurement sheet early; verifies Minikube-to-VM reachability; integrates Hybrid after receiving accepted VM, image and Kubernetes handoffs; records comparison evidence.

## Handoff principle
Every transfer must identify repository path, commit/tag, configuration, commands, test evidence, open issues and receiver decision. Never commit real credentials.


## Proposal roster — CET322 SecureLearn

The submitted proposal lists these six team members:

- Mahmoud Wajih
- Amr
- Mohamed Essam Mohamed
- Yousif Alaa
- Mahmoud Ahmed Abohany
- Mohamed Mahmoud Ramzy

The proposal lists six role descriptions: Team Lead, Application Developer, VM Engineer, Container Engineer, Kubernetes Engineer, and Integration & Measurement Lead. It does not explicitly pair each name with a role. Existing handoff records identify Amr as Kubernetes Engineer and Yousif Alaa as Container Engineer. Do not infer the remaining individual role assignments from list order; confirm them with the team before finalizing the contribution statement.
