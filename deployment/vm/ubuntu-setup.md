# Ubuntu Server VM Setup — Stage 1

This is the reproducible handoff guide for the VM workstream. Record the actual Ubuntu release, VirtualBox network mode, allocated CPU/RAM/disk and guest IP in the team evidence before declaring Stage 1 complete.

## 1. Prepare Ubuntu and install packages

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3 python3-venv python3-pip postgresql postgresql-contrib nginx git
sudo systemctl enable --now postgresql nginx
sudo systemctl status postgresql nginx --no-pager
```

## 2. Create the service account and place the application

Use the agreed repository revision / handoff commit. The repository root must remain `/opt/securelearn/repo`, because Gunicorn imports the `app` package from that directory.

```bash
sudo useradd --system --create-home --home-dir /opt/securelearn --shell /usr/sbin/nologin securelearn
sudo mkdir -p /opt/securelearn
sudo chown "$USER":"$USER" /opt/securelearn
git clone <REPOSITORY_URL> /opt/securelearn/repo
sudo chown -R securelearn:www-data /opt/securelearn/repo
```

If the service account already exists, inspect it rather than re-creating it. If the repository is already cloned, check out the approved handoff branch/commit rather than cloning over it.

## 3. Create the database

Follow [postgresql-setup.md](postgresql-setup.md). Apply `database/schema.sql` and `database/seed.sql` before starting the service.

## 4. Install Python dependencies

```bash
cd /opt/securelearn/repo
sudo -u securelearn python3 -m venv .venv
sudo -u securelearn .venv/bin/pip install --upgrade pip
sudo -u securelearn .venv/bin/pip install -r requirements.txt
```

The application imports values from process environment variables or a repository-root `.env` file. On the VM, prefer a protected systemd environment file rather than storing secrets beside source code:

```bash
sudo install -d -m 750 -o root -g www-data /etc/securelearn
sudo install -m 640 -o root -g www-data /dev/null /etc/securelearn/securelearn.env
sudo nano /etc/securelearn/securelearn.env
```

The environment file must contain:

```dotenv
APP_ENV=production
SECRET_KEY=<long-random-secret>
DATABASE_URL=postgresql://securelearn_app:<url-encoded-password>@127.0.0.1:5432/securelearn_db
```

Use a URL-encoded password if it contains reserved URL characters. Never commit this file.

## 5. Install the systemd service

Review [securelearn.service.example](securelearn.service.example), ensuring its user, group and paths match the steps above. Then:

```bash
sudo cp deployment/vm/securelearn.service.example /etc/systemd/system/securelearn.service
sudo systemctl daemon-reload
sudo systemctl enable --now securelearn
sudo systemctl status securelearn --no-pager
curl -fsS http://127.0.0.1:5000/health
```

Expected health response: `{"application":"ok","database":"connected"}`.

## 6. Configure Nginx

The Nginx template assumes the repository is at `/opt/securelearn/repo`.

```bash
sudo cp deployment/vm/nginx.conf /etc/nginx/sites-available/securelearn
sudo rm -f /etc/nginx/sites-enabled/default
sudo ln -s /etc/nginx/sites-available/securelearn /etc/nginx/sites-enabled/securelearn
sudo nginx -t
sudo systemctl reload nginx
```

## 7. Verify from the host computer

Find the guest IP with `hostname -I`, then from the host browser open `http://<VM-IP>/`. Also test:

- `http://<VM-IP>/health`
- `http://<VM-IP>/quiz`
- Submit a quiz and review its result.
- Open `http://<VM-IP>/history` and confirm the attempt is listed.
- Restart the service and VM; repeat the host-browser checks.

Host-browser access through Nginx is an acceptance requirement. A successful localhost test inside Ubuntu does not prove the VM/network/Nginx requirement.

## 8. Useful operations

```bash
sudo systemctl status securelearn nginx postgresql --no-pager
sudo journalctl -u securelearn -n 100 --no-pager
sudo nginx -t
sudo systemctl restart securelearn
sudo systemctl restart nginx
sudo systemctl restart postgresql
```

Do not record a passing VM test until the VM engineer has executed it and saved screenshots/logs under `evidence/stage-1-vm/`.
