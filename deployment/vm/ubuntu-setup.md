# Ubuntu Server VM ? Hybrid Database Foundation

This runbook is reserved for preparing the Ubuntu Server VM used as the PostgreSQL database endpoint for Stage 4 Hybrid. It is a separate infrastructure prerequisite, not Stage 1.

Record VirtualBox version, Ubuntu release, VM name, CPU/RAM/disk allocation, network mode, and the VM's actual IP address. Do not assume sample addresses or expose the VM beyond the required test network.

The VM foundation only needs to provide the PostgreSQL service and a restricted network path for the Hybrid application. Do not treat this as a Flask, Gunicorn, or Nginx application deployment.
