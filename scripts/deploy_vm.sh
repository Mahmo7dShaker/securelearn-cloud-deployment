#!/usr/bin/env bash
set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
APP_DIR="${APP_DIR:-$(cd -- "$SCRIPT_DIR/.." && pwd)}"
SOURCE_ENV="${SOURCE_ENV:-$APP_DIR/.env}"
VENV="${VENV:-$APP_DIR/.venv}"
APP_USER="${APP_USER:-$(stat -c '%U' "$APP_DIR")}"

if [[ "${EUID}" -ne 0 ]]; then
  echo "Run with: sudo bash scripts/deploy_vm.sh" >&2
  exit 1
fi
[[ -d "$APP_DIR/app" ]] || { echo "Application directory missing: $APP_DIR" >&2; exit 1; }
[[ -s "$SOURCE_ENV" ]] || { echo "Existing environment file missing: $SOURCE_ENV" >&2; exit 1; }
[[ -x "$VENV/bin/gunicorn" ]] || { echo "Gunicorn virtualenv missing: $VENV" >&2; exit 1; }
[[ -x "$VENV/bin/python" ]] || { echo "Python virtualenv missing: $VENV" >&2; exit 1; }

echo "[1/7] Validating the existing application environment and database..."
cd "$APP_DIR"
set -a
# shellcheck disable=SC1090
source "$SOURCE_ENV"
set +a
[[ -n "${DATABASE_URL:-}" && "$DATABASE_URL" != *CHANGE_ME* ]] || { echo "DATABASE_URL is missing or still a placeholder." >&2; exit 1; }
[[ -n "${SECRET_KEY:-}" && "${#SECRET_KEY}" -ge 32 ]] || { echo "SECRET_KEY is missing or too short." >&2; exit 1; }
"$VENV/bin/python" - <<'PY'
import os, psycopg
with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=5) as conn:
    with conn.cursor() as cur:
        cur.execute("SELECT current_database(), current_user")
        db, role = cur.fetchone()
        if db != "securelearn_db" or role != "securelearn_app":
            raise SystemExit(f"Unexpected database identity: {db}/{role}")
print("Existing SecureLearn database connection: PASS")
PY

echo "[2/7] Installing Nginx..."
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y nginx

echo "[3/7] Preparing a protected production environment file..."
install -d -o root -g "$APP_USER" -m 0750 /etc/securelearn
"$VENV/bin/python" - "$SOURCE_ENV" /etc/securelearn/securelearn.env <<'PY'
import sys
from pathlib import Path
from dotenv import dotenv_values
source, target = map(Path, sys.argv[1:])
values = dotenv_values(source)
required = ("DATABASE_URL", "SECRET_KEY")
if any(not values.get(k) for k in required):
    raise SystemExit("Required environment variable missing.")
values["APP_ENV"] = "production"
values["SESSION_COOKIE_SECURE"] = "0"  # HTTP-only lab VM; enable only after TLS is configured.
def quote(value):
    return '"' + str(value).replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"'
content = "".join(f"{key}={quote(value)}\n" for key, value in values.items() if value is not None)
target.write_text(content)
PY
chown root:"$APP_USER" /etc/securelearn/securelearn.env
chmod 0640 /etc/securelearn/securelearn.env

echo "[4/7] Installing the SecureLearn systemd unit..."
cat >/etc/systemd/system/securelearn.service <<EOF
[Unit]
Description=SecureLearn Flask application
After=network.target postgresql.service
Requires=postgresql.service

[Service]
Type=simple
User=$APP_USER
Group=$APP_USER
WorkingDirectory=$APP_DIR
EnvironmentFile=/etc/securelearn/securelearn.env
ExecStart=$VENV/bin/gunicorn --workers 2 --bind 127.0.0.1:5000 --access-logfile - --error-logfile - --timeout 60 'app:create_app()'
Restart=on-failure
RestartSec=5
UMask=0077
NoNewPrivileges=true
PrivateTmp=true

[Install]
WantedBy=multi-user.target
EOF
chmod 0644 /etc/systemd/system/securelearn.service

echo "[5/7] Configuring the Nginx reverse proxy..."
cat >/etc/nginx/sites-available/securelearn <<'EOF'
server {
    listen 80 default_server;
    listen [::]:80 default_server;
    server_name _;

    client_max_body_size 64k;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_connect_timeout 5s;
        proxy_read_timeout 60s;
    }
}
EOF
rm -f /etc/nginx/sites-enabled/default
ln -sfn /etc/nginx/sites-available/securelearn /etc/nginx/sites-enabled/securelearn
nginx -t

echo "[6/7] Enabling and starting services..."
systemctl daemon-reload
systemctl enable --now postgresql
systemctl enable --now securelearn
systemctl enable --now nginx
systemctl restart securelearn nginx

echo "[7/7] Verifying the deployed application..."
for attempt in $(seq 1 20); do
  if curl --fail --silent http://127.0.0.1/health >/tmp/securelearn-health.json; then break; fi
  sleep 2
done
cat /tmp/securelearn-health.json
curl --fail --silent --output /dev/null --write-out 'homepage_http_status=%{http_code}\n' http://127.0.0.1/
systemctl --no-pager --full status securelearn nginx postgresql | sed -n '1,100p'
echo
echo "VM deployment completed. Local HTTP endpoint: http://127.0.0.1/"
echo "For host-browser access, use the VM address shown by: ip -brief address"
echo "No database was created or replaced. Existing DB and credentials were reused."
