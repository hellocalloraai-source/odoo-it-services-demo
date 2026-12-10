# Deploying CalERP to production

This guide assumes the Docker install from [INSTALL.md](INSTALL.md).

## Sizing

| Users (concurrent) | vCPU | RAM | `WORKERS` | Disk |
| --- | --- | --- | --- | --- |
| up to 15 | 2 | 4 GB | 3 | 40 GB SSD |
| 15–50 | 4 | 8 GB | 6–8 | 80 GB SSD |
| 50–150 | 8 | 16 GB | 12–16 | 160 GB SSD, PostgreSQL on its own server |

Each worker can use up to about 2.5 GB at peak (`limit_memory_hard` in `deploy/odoo.conf.template`). The cron worker is extra.

## HTTPS reverse proxy

`deploy/nginx-calerp.conf` is a ready nginx site. Replace `erp.example.in` and the certificate paths, then:

```bash
sudo cp deploy/nginx-calerp.conf /etc/nginx/sites-available/calerp
sudo ln -s /etc/nginx/sites-available/calerp /etc/nginx/sites-enabled/
sudo certbot --nginx -d erp.example.in       # free Let's Encrypt certificate
sudo nginx -t && sudo systemctl reload nginx
```

The compose file binds CalERP to `127.0.0.1` only, so it is reachable through the proxy and not directly from the internet. `proxy_mode = True` is already set so Odoo trusts the proxy's `X-Forwarded-*` headers. After going live, set *Settings* > *Technical* > *System Parameters* > `web.base.url` to `https://erp.example.in` and add `web.base.url.freeze = True`.

## Backups

Back up both the database and the filestore (attachments). A nightly job on the host:

```bash
#!/usr/bin/env bash
set -euo pipefail
C="docker compose -f /srv/calerp/calerp/deploy/docker-compose.yml --env-file /srv/calerp/calerp/deploy/.env"
STAMP=$(date +%F)
mkdir -p /backups/calerp
$C exec -T db pg_dump -U odoo -Fc calerp > /backups/calerp/calerp-$STAMP.dump
$C exec -T calerp tar -C /var/lib/odoo -cz filestore/calerp > /backups/calerp/filestore-$STAMP.tgz
find /backups/calerp -mtime +30 -delete
```

Copy `/backups/calerp` off the server (object storage or another site). Test a restore every quarter:

```bash
$C exec -T db createdb -U odoo calerp_restore
$C exec -T db pg_restore -U odoo -d calerp_restore < calerp-YYYY-MM-DD.dump
```

## Upgrading CalERP

```bash
git pull
C="docker compose -f deploy/docker-compose.yml --env-file deploy/.env"
$C build
# back up first (see above)
$C stop calerp
$C run --rm calerp init      # on an existing database this upgrades all modules ("-u all")
$C up -d
```

To upgrade a single module: `$C run --rm calerp odoo -c /etc/odoo/odoo.conf -d calerp -u calerp_approvals --stop-after-init --no-http`.

## Security checklist

- [ ] `ADMIN_PASSWD` and `DB_PASSWORD` are long random values; `deploy/.env` is readable by root only (`chmod 600`) and never committed (it is in `.gitignore`).
- [ ] The `admin` password is changed and two-factor authentication is on for administrators (*My Preferences* > *Account Security*).
- [ ] The database manager is disabled (`list_db = False`, already set) so `/web/database` cannot be used to drop or download databases.
- [ ] Only ports 80 and 443 are open in the firewall; 8069, 8072 and 5432 are not exposed.
- [ ] HTTPS is enforced (the nginx file redirects HTTP and sets HSTS).
- [ ] Backups run nightly, are stored off-site, and a restore has been tested.
- [ ] Users have the least access they need (see [USER_GUIDE.md](USER_GUIDE.md)); auditors use the read-only Auditor role.
- [ ] OS security updates are automatic (`unattended-upgrades`), and the image is rebuilt monthly to pick up Odoo 19 fixes.

## Monitoring

- Container health: `docker compose ps` and `docker compose logs -f calerp`.
- Odoo writes request and cron logs to the container log; ship them to your log system with Docker's logging driver if needed.
- Watch disk space for the `calerp-data` (filestore) and `calerp-db` volumes.
