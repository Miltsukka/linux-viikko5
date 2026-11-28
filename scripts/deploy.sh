#!/usr/bin/env bash
# Installed once as a root-owned SSH deployment entrypoint.
set -Eeuo pipefail
umask 022
exec 9>/run/lock/viikko5-deploy.lock
flock 9
base=/opt/viikko5
install -d -m 755 "$base/releases"
release=$(mktemp -d "$base/releases/release.XXXXXXXX")
chown week5deploy:week5deploy "$release"
# Extract and build as the unprivileged deployment account.
runuser -u week5deploy -- tar -xf - -C "$release" --no-same-owner --no-same-permissions
if find "$release" -type l -print -quit | grep -q .; then
    echo 'Unexpected symlink in upload' >&2; exit 1
fi
sha=$(cat "$release/VERSION")
[[ "$sha" =~ ^[a-f0-9]{40}$ ]]
echo "Received code for $sha"
runuser -u week5deploy -- python3 -m venv "$release/.venv"
runuser -u week5deploy -- "$release/.venv/bin/pip" install --disable-pip-version-check -r "$release/requirements.txt"
chown -R root:root "$release"
chmod 755 "$release"
# Validate Nginx before touching the live service. Restore old snippet on failure.
snippet=/etc/nginx/snippets/viikko5.conf
backup=$(mktemp)
cp "$snippet" "$backup"
install -m 644 "$release/config/nginx-viikko5.conf" "$snippet"
if ! nginx -t; then
    install -m 644 "$backup" "$snippet"
    rm -f "$backup"
    exit 1
fi
rm -f "$backup"
install -m 644 "$release/config/viikko5.service" /etc/systemd/system/viikko5.service
ln -sfn "$release" "$base/current"
systemctl daemon-reload
systemctl enable viikko5.service
systemctl restart viikko5.service
systemctl reload nginx
for i in $(seq 1 30); do
    if actual=$(curl --fail --silent --max-time 5 http://127.0.0.1/viikko5/health | python3 -c 'import json,sys; print(json.load(sys.stdin)["sha"])' 2>/dev/null) && [[ "$actual" == "$sha" ]]; then
        echo "Health check passed: $actual"; exit 0
    fi
    sleep 2
done
echo 'Health check failed' >&2
exit 1
