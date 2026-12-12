# Ubuntu Server VM Setup — Stage 1

**Stage status:** In Progress. This guide describes the intended deployment procedure; it is not evidence that the VM has been deployed or accepted.

Record the actual Ubuntu release, VirtualBox version, network mode, allocated CPU/RAM/disk, guest IP, package versions, and application revision in the Stage 1 evidence before acceptance.

## 1. Prepare Ubuntu and install packages

```bash
sudo apt update
sudo apt upgrade -y
sudo apt install -y python3 python3-venv python3-pip postgresql postgresql-contrib nginx git
sudo systemctl enable --now postgresql nginx
sudo systemctl status postgresql nginx --no-pager
```

## 2. Create the service account and place the application

Use the agreed repository revision and record its commit SHA. The application repository root must remain /opt/securelearn/repo because Gunicorn imports the app package from that directory.

```bash
sudo useradd --system --create-home --home-dir /opt/securelearn --shell /usr/sbin/nologin securelearn
sudo mkdir -p /opt/securelearn
sudo chown "$USER":"$USER" /opt/securelearn
git clone <REPOSITORY_URL> /opt/securelearn/repo
sudo chown -R securelearn:www-data /opt/securelearn/repo
```

If the service account already exists, inspect it rather than recreating it. If the repository is already cloned, check out the approved handoff commit rather than cloning over it.

## 3. Create and initialize the database

Follow postgresql-setup.md. Apply database/schema.sql and database/seed.sql. The current awareness content importer must be run after Python dependencies are installed.

## 4. Install Python dependencies and import content

```bash
cd /opt/securelearn/repo
sudo -u securelearn python3 -m venv .venv
sudo -u securelearn .venv/bin/pip install --upgrade pip
sudo -u securelearn .venv/bin/pip install -r requirements.txt
sudo -u securelearn .venv/bin/python scripts/import_awareness_content.py
```

The idempotent importer loads 15 learning modules and activates 32 questions across 10 categories. Run it after schema and seed initialization, and repeat it after deploying a revision that updates the versioned content.

## 5. Configure protected runtime environment

The application reads process environment variables or a repository-root .env file. On the VM, prefer a protected systemd environment file rather than storing secrets beside source code.

```bash
sudo install -d -m 750 -o root -g www-data /etc/securelearn
sudo install -m 640 -o root -g www-data /dev/null /etc/securelearn/securelearn.env
sudo nano /etc/securelearn/securelearn.env
```

The environment file must contain placeholders replaced locally with actual private values:

```dotenv
APP_ENV=production
SECRET_KEY=<long-random-secret>
DATABASE_URL=postgresql://securelearn_app:<url-encoded-password>@127.0.0.1:5432/securelearn_db
```

Use a URL-encoded password if it contains reserved URL characters. Never commit this file or include its contents in screenshots/logs.

## 6. Install the systemd service

Review securelearn.service.example and ensure its user, group, paths, and environment-file reference match the actual VM setup.

```bash
sudo cp deployment/vm/securelearn.service.example /etc/systemd/system/securelearn.service
sudo systemctl daemon-reload
sudo systemctl enable --now securelearn
sudo systemctl status securelearn --no-pager
curl -fsS http://127.0.0.1:5000/health
```

Expected health response: application status ok and database status connected.

> **Execution blocker:** deployment/vm/nginx.conf is currently a placeholder, not a valid Nginx server configuration. Do not copy or enable it as-is. The VM workstream must replace it with the reviewed reverse-proxy server block and validate it with nginx -t before continuing.

## 7. Configure Nginx

The Nginx template assumes the repository is at /opt/securelearn/repo.

```bash
sudo cp deployment/vm/nginx.conf /etc/nginx/sites-available/securelearn
sudo rm -f /etc/nginx/sites-enabled/default
sudo ln -s /etc/nginx/sites-available/securelearn /etc/nginx/sites-enabled/securelearn
sudo nginx -t
sudo systemctl reload nginx
```

## 8. Verify from the host computer

Find the guest IP with hostname -I, then from the host browser open http://<VM-IP>/. Also test:

- http://<VM-IP>/health
- http://<VM-IP>/academy and open a learning module.
- http://<VM-IP>/quiz and select a category; verify the selected topic displays its current questions.
- Submit a quiz and review the score, correct/incorrect answers, and explanations.
- Open http://<VM-IP>/history and confirm the attempt is listed.
- Restart the application service and VM; repeat the host-browser checks.

Host-browser access through Nginx is an acceptance requirement. A successful localhost test inside Ubuntu does not prove the VM/network/Nginx requirement.

## 9. Useful operations

```bash
sudo systemctl status securelearn nginx postgresql --no-pager
sudo journalctl -u securelearn -n 100 --no-pager
sudo nginx -t
sudo systemctl restart securelearn
sudo systemctl restart nginx
sudo systemctl restart postgresql
```

Do not record a passing VM test until the VM workstream has executed it and saved screenshots/logs under evidence/stage-1-vm/.
