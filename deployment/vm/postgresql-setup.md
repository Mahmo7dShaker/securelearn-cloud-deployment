# PostgreSQL on the Hybrid VM Database Foundation

This runbook covers PostgreSQL installation and configuration on the separate Ubuntu VM required by Stage 4 Hybrid. It is not part of Stage 1 application delivery.

Record the PostgreSQL version, database name, least-privilege application role, listener configuration, firewall/access policy, and successful local connection. When the Stage 3/4 network is ready, verify remote access from the intended source path only.

Supply credentials through an approved secure channel. Never commit passwords, private keys, connection strings containing secrets, or PostgreSQL Secret values to Git.
