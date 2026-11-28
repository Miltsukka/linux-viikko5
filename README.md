# Linux Administration – Week 5

Self-hosted Flask/Gunicorn chat using Ollama and an isolated MariaDB database.

- Chat: http://195.148.23.82/viikko5/
- Documentation: http://195.148.23.82/viikko5/documentation/
- Health: http://195.148.23.82/viikko5/health

## Local CI

Run `python3 -m venv .venv`, activate it, install `requirements-dev.txt`, then `ruff check .` and `python -m pytest -q`. Tests mock Ollama and MariaDB.

## Server setup (Ubuntu 24.04)

1. Inspect `free -h`, `df -h`, `ss -ltnp`, and existing units before installing. This configuration assumes 8055 and 11434 are free. Keep the existing MySQL service intact.
2. Install Python, venv, curl, Docker, Git and Ollama. Enable Docker and Ollama. Set Ollama host to 127.0.0.1:11434, one loaded model and one parallel request. Pull `qwen2.5:0.5b` and check memory.
3. Create non-login `week5web` and a separate `week5deploy` account. Configure isolated MariaDB 11.4 with a persistent volume, `--network none`, `--skip-networking` and socket mount `/srv/viikko5-db/socket:/run/mysqld`. Use `config/schema.sql` as root and create `week5web@localhost` with SELECT and INSERT on `viikko5.*`. Do not change the old MySQL instance.
4. Create `/etc/viikko5/app.env` owned by root:week5web, mode 0640. Supply DB_USER, DB_PASSWORD, DB_NAME, DB_SOCKET, SECRET_KEY, OLLAMA_URL and OLLAMA_MODEL; root database settings belong in a separate 0600 file. Never commit either file.
5. Create an initially empty `/etc/nginx/snippets/viikko5.conf`. Add `include /etc/nginx/snippets/viikko5.conf;` inside the existing HTTP server block. Run `sudo nginx -t` before reload. Do not replace other locations.
6. Install `scripts/deploy.sh` as `/usr/local/sbin/viikko5-deploy`, root-owned, mode 0755. Give only this command to `week5deploy` via sudoers, validated with visudo. Generate a separate Ed25519 SSH key; add its public key to the deployment user's authorized_keys with `restrict,command="sudo -n /usr/local/sbin/viikko5-deploy"`. The private key stays in GitHub Actions secrets. Pin the actual server's SSH host key from the trusted server console. The helper is a bootstrap component: changes to it require a separate administrative installation. Trusted main commits supply service and proxy configuration; protect main and limit write access because deployment is privileged.
7. Set repository Actions secrets `SSH_PRIVATE_KEY`, `SSH_KNOWN_HOSTS`, `SERVER_HOST`. Choose a secure SSH ingress arrangement; if public port 22 is needed for hosted runners, verify key-only login and no root SSH, and document exposure. Never expose application or model ports.
8. Push to main. The pipeline sends a Git archive with VERSION from github.sha. The root-owned helper installs dependencies as the deployment user, sets up a root-owned release, validates Nginx, restarts viikko5 only, and compares the live SHA. The workflow also checks the public health endpoint.

## Verification and documentation

Update evidence.txt with actual tests, sanitised server output and workflow links before submitting. The public documentation page renders that file. Redact passwords, private keys, authentication hashes and unrelated secrets. The HTTP coursework demo is not suitable for confidential conversations. Previous Week 4 replication targets viikko2, not the separate Week 5 container database.
