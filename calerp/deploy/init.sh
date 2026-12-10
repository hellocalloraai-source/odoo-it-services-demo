#!/usr/bin/env bash
# First-time setup: create the CalERP database with every module installed and
# India defaults applied. Safe to re-run: it upgrades instead when the DB exists.
set -euo pipefail
/usr/local/bin/calerp-entrypoint.sh true   # renders /etc/odoo/odoo.conf
DB="${DB_NAME:-calerp}"
if psql "postgresql://${DB_USER}:${DB_PASSWORD}@${DB_HOST:-db}:${DB_PORT:-5432}/postgres" -tAc \
     "select 1 from pg_database where datname='${DB}'" | grep -q 1; then
    echo "Database ${DB} exists: upgrading all modules"
    exec odoo -c /etc/odoo/odoo.conf -d "$DB" -u all --stop-after-init --no-http
fi
echo "Creating database ${DB} and installing CalERP (this takes several minutes)"
odoo -c /etc/odoo/odoo.conf -d "$DB" -i calerp --stop-after-init --no-http \
    --load-language=en_IN
echo "Done. Sign in as 'admin' with password 'admin' and change it immediately (Settings > Users)."
