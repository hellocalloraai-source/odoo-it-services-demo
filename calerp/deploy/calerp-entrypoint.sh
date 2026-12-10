#!/usr/bin/env bash
# Render /etc/odoo/odoo.conf from the environment, then hand over to the
# official Odoo entrypoint.
set -euo pipefail

: "${DB_HOST:=db}" "${DB_PORT:=5432}" "${DB_USER:=odoo}" "${DB_NAME:=calerp}"
: "${WORKERS:=2}" "${SMTP_SERVER:=localhost}" "${SMTP_PORT:=25}" "${SMTP_SSL:=False}"
: "${SMTP_USER:=False}" "${SMTP_PASSWORD:=False}" "${EMAIL_FROM:=False}"
if [[ -z "${DB_PASSWORD:-}" ]]; then echo "DB_PASSWORD is not set" >&2; exit 1; fi
if [[ -z "${ADMIN_PASSWD:-}" || "${ADMIN_PASSWD}" == "change-me" ]]; then
    echo "ADMIN_PASSWD (the database manager master password) must be set to a strong value" >&2; exit 1
fi
OCA_ADDONS_PATH="$(find /opt/oca -mindepth 1 -maxdepth 1 -type d | sort | paste -sd, -)"
export DB_HOST DB_PORT DB_USER DB_PASSWORD DB_NAME WORKERS ADMIN_PASSWD OCA_ADDONS_PATH \
    SMTP_SERVER SMTP_PORT SMTP_USER SMTP_PASSWORD SMTP_SSL EMAIL_FROM
envsubst < /etc/odoo/odoo.conf.template > /etc/odoo/odoo.conf
chmod 600 /etc/odoo/odoo.conf

exec /entrypoint.sh "$@"
