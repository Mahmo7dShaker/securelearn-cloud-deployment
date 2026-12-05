# Stage 4 – Hybrid Workstream

Owner: Integration & Measurement Lead, supported by VM and Kubernetes Engineers.

Use the Stage 2 application image in the Stage 3 Kubernetes Deployment and connect it to PostgreSQL running on the Hybrid VM database foundation through the VM reachable IP.

Start early Minikube-to-VM connectivity checks as soon as both environments are available. Final hybrid integration requires accepted VM database/network, image and Kubernetes handoffs.

Acceptance: successful database reads/writes, quiz attempt persistence after application Pod deletion/recreation, architecture diagram, placement rationale and documented measurements. Do not create a replacement database for this stage.
