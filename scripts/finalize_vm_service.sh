#!/usr/bin/env bash
set -Eeuo pipefail

# Run from the repository root with: sudo bash scripts/finalize_vm_service.sh
APP_DIR="${APP_DIR:-/home/mahmoudshaker/SecureLearn}"
APP_USER="${APP_USER:-mahmoudshaker}"
ENV_FILE="/etc/securelearn/securelearn.env"
VENV="$APP_DIR/.venv"
UNIT="/etc/systemd/system/securelearn.service"

if [[ "$EUID" -ne 0 ]]; then echo "Run with sudo: sudo bash scripts/finalize_vm_service.sh" >&2; exit 1; fi
[[ -d "$APP_DIR/app" ]] || { echo "Application directory missing." >&2; exit 1; }
[[ -x "$VENV/bin/gunicorn" ]] || { echo "Current repository Gunicorn is missing." >&2; exit 1; }
[[ -x "$VENV/bin/python" ]] || { echo "Current repository Python is missing." >&2; exit 1; }
[[ -s "$ENV_FILE" ]] || { echo "Protected environment file is missing." >&2; exit 1; }
id "$APP_USER" >/dev/null
id -nG "$APP_USER" | tr ' ' '\n' | grep -qx "$(stat -c %G "$ENV_FILE")" || { echo "Application user cannot read the protected environment file." >&2; exit 1; }
"$VENV/bin/python" -c 'import gunicorn, psycopg, flask' || { echo "Current virtualenv dependencies are incomplete." >&2; exit 1; }

STAMP=$(date +%Y%m%d-%H%M%S)
install -d -m 0700 /var/backups/securelearn
if [[ -f "$UNIT" ]]; then cp -a "$UNIT" "/var/backups/securelearn/securelearn.service.$STAMP.bak"; fi
cat >"$UNIT" <<EOF
[Unit]
Description=SecureLearn Flask application
After=network.target postgresql.service
Requires=postgresql.service

[Service]
Type=simple
User=$APP_USER
Group=$APP_USER
WorkingDirectory=$APP_DIR
EnvironmentFile=$ENV_FILE
ExecStart=$VENV/bin/gunicorn --workers 2 --bind 127.0.0.1:5000 --access-logfile - --error-logfile - --timeout 60 'app:create_app()'
Restart=on-failure
RestartSec=5
UMask=0077
NoNewPrivileges=true
PrivateTmp=true

[Install]
WantedBy=multi-user.target
EOF
chmod 0644 "$UNIT"
systemd-analyze verify "$UNIT"
systemctl daemon-reload
systemctl enable securelearn
systemctl restart securelearn
for i in $(seq 1 20); do if curl --fail --silent http://127.0.0.1/health >/dev/null; then break; fi; sleep 1; done
curl --fail --silent http://127.0.0.1/health
systemctl is-active securelearn nginx postgresql
systemctl show securelearn -p WorkingDirectory -p ExecStart --no-pager
