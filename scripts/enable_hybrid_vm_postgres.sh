#!/usr/bin/env bash
set -Eeuo pipefail

# Run only after reviewing the source IP recorded in deployment/hybrid/README.md.
# Current observed Minikube node source: 192.168.49.2/32.
VM_IP="${VM_IP:-192.168.73.128}"
MINIKUBE_SOURCE_CIDR="${MINIKUBE_SOURCE_CIDR:-192.168.49.2/32}"
PG_VERSION="18"
PG_CLUSTER="main"
PG_CONF="/etc/postgresql/$PG_VERSION/$PG_CLUSTER/postgresql.conf"
PG_HBA="/etc/postgresql/$PG_VERSION/$PG_CLUSTER/pg_hba.conf"

if [[ "$EUID" -ne 0 ]]; then echo "Run with sudo: sudo bash scripts/enable_hybrid_vm_postgres.sh" >&2; exit 1; fi
ip -4 -o addr show | grep -Fq "$VM_IP/" || { echo "VM address $VM_IP is not assigned; update VM_IP after inspection." >&2; exit 1; }
[[ -f "$PG_CONF" && -f "$PG_HBA" ]] || { echo "Expected PostgreSQL 18 configuration not found." >&2; exit 1; }

ROLE_SCRAM=$(runuser -u postgres -- psql -Atqc "SELECT rolpassword LIKE 'SCRAM-SHA-256$%' FROM pg_authid WHERE rolname='securelearn_app'")
[[ "$ROLE_SCRAM" == "t" ]] || { echo "securelearn_app does not have a SCRAM password; refusing network enablement." >&2; exit 1; }
runuser -u postgres -- psql -d securelearn_db -Atqc 'SELECT 1' | grep -qx 1 || { echo "Existing database health check failed." >&2; exit 1; }

STAMP=$(date +%Y%m%d-%H%M%S)
BACKUP="/var/backups/securelearn/hybrid-postgres-$STAMP"
install -d -m 0700 "$BACKUP"
cp -a "$PG_CONF" "$BACKUP/postgresql.conf"
cp -a "$PG_HBA" "$BACKUP/pg_hba.conf"
runuser -u postgres -- pg_dump -Fc securelearn_db >"$BACKUP/securelearn_db.dump"
chmod 0600 "$BACKUP/securelearn_db.dump"
pg_restore --list "$BACKUP/securelearn_db.dump" >/dev/null
echo "Verified database backup: $BACKUP/securelearn_db.dump"

python3 - "$PG_CONF" "$PG_HBA" "$VM_IP" "$MINIKUBE_SOURCE_CIDR" <<'PY'
import sys
from pathlib import Path
conf, hba, vm_ip, source = map(Path, sys.argv[1:])
text=conf.read_text()
line=f"listen_addresses = '127.0.0.1,{vm_ip}'"
lines=text.splitlines()
for i,s in enumerate(lines):
    if s.lstrip().startswith('listen_addresses') and not s.lstrip().startswith('#'):
        lines[i]=line
        break
else:
    lines.append(line)
conf.write_text('\n'.join(lines)+'\n')
rule=f"host    securelearn_db    securelearn_app    {source}    scram-sha-256"
htext=hba.read_text()
if rule not in htext.splitlines():
    lines=htext.splitlines()
    index=next((i for i,s in enumerate(lines) if s.strip() and not s.lstrip().startswith('#')),len(lines))
    lines.insert(index,rule)
    hba.write_text('\n'.join(lines)+'\n')
PY

if command -v ufw >/dev/null 2>&1 && ufw status | grep -q 'Status: active'; then
  ufw allow from "${MINIKUBE_SOURCE_CIDR%/*}" to "$VM_IP" port 5432 proto tcp
else
  echo "UFW is not active; no firewall policy was changed. pg_hba.conf remains restricted to the observed /32 source."
fi

pg_ctlcluster "$PG_VERSION" "$PG_CLUSTER" restart
pg_isready -h "$VM_IP" -p 5432 -d securelearn_db -U securelearn_app
ss -ltn | grep -F "$VM_IP:5432"
curl --fail --silent http://127.0.0.1/health
printf '\nBackup: %s\nAllowed source: %s\n' "$BACKUP" "$MINIKUBE_SOURCE_CIDR"
