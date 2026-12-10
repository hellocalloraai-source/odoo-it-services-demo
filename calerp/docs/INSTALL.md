# Installing CalERP

CalERP runs on **Odoo 19 Community**, **PostgreSQL 16** and **Python 3.12+**. There are two ways to install it.

| Option | Use it for |
| --- | --- |
| A. Docker (recommended) | Servers: staging and production |
| B. Source install | Development, or servers where Docker is not allowed |

Both install the same thing: Odoo 19 Community, 22 pinned OCA repositories (`deploy/oca-repos.txt`) and the CalERP modules in `addons/`.

## A. Docker

### Requirements

- Linux server with Docker Engine 24+ and the Docker Compose plugin
- 2 vCPU and 4 GB RAM minimum (see sizing in [DEPLOYMENT.md](DEPLOYMENT.md))
- Outbound HTTPS to github.com during the build (to fetch the OCA modules)

### Steps

```bash
git clone -b claude/project-thread-gqdbg4 https://github.com/hellocalloraai-source/odoo-it-services-demo.git
cd odoo-it-services-demo/calerp

cp deploy/.env.example deploy/.env
# Edit deploy/.env:
#   DB_PASSWORD  a long random password for PostgreSQL
#   ADMIN_PASSWD a long random master password (database manager). The container refuses to start with "change-me".
#   WORKERS      (CPU cores x 2) + 1
#   SMTP_*       optional outgoing mail settings

C="docker compose -f deploy/docker-compose.yml --env-file deploy/.env"
$C build                 # Odoo 19 image + OCA modules + CalERP addons
$C up -d db              # start PostgreSQL first
$C run --rm calerp init  # create the 'calerp' database and install everything (about 3 minutes)
$C up -d                 # start CalERP
```

> Run `init` **before** `up -d`. If the CalERP server starts first, Odoo creates an empty database with the same name and the two processes collide.

CalERP now listens on `127.0.0.1:8069` (web) and `127.0.0.1:8072` (live notifications). Put a reverse proxy with HTTPS in front of it: see [DEPLOYMENT.md](DEPLOYMENT.md) and `deploy/nginx-calerp.conf`.

### First sign-in

1. Open the site and sign in as **admin** with password **admin**.
2. Change the password immediately: avatar menu > *My Preferences* > *Account Security*.
3. Set your company details: *Settings* > *Companies* > *My Company*. Enter the legal name, address, **GSTIN** (Tax ID), state, logo, phone and email. The state drives intra-state (CGST+SGST) versus inter-state (IGST) tax selection.
4. Configure outgoing mail if you did not set SMTP in `.env`: *Settings* > *Technical* > *Outgoing Mail Servers* (enable developer mode first).
5. Create users and give them roles: see [USER_GUIDE.md](USER_GUIDE.md).

### What the installer sets up

The `calerp` module, on a database with no journal entries yet:

- sets the main company's country to India and loads the **Indian chart of accounts** with GST taxes (CGST, SGST, IGST, cess), Indian fiscal positions, and INR as company currency;
- sets the time zone to Asia/Kolkata for existing users;
- makes the CalERP dashboard the home screen for current and future users.

If the company already has journal entries, the chart of accounts is left untouched and a warning is logged.

## B. Source install (development)

```bash
# 1. System packages (Debian/Ubuntu)
sudo apt install -y git python3-venv python3-dev build-essential libpq-dev libxml2-dev \
    libxslt1-dev libldap2-dev libsasl2-dev libjpeg-dev zlib1g-dev postgresql-16 wkhtmltopdf

# 2. Odoo 19 Community
git clone --depth 1 -b 19.0 https://github.com/odoo/odoo.git /opt/odoo19
python3 -m venv /opt/venv
/opt/venv/bin/pip install -r /opt/odoo19/requirements.txt
/opt/venv/bin/pip install -r calerp/deploy/requirements.txt

# 3. OCA modules at the pinned commits
calerp/deploy/fetch_oca.sh /opt/oca

# 4. A PostgreSQL role for Odoo
sudo -u postgres createuser -d -P odoo
```

Create `odoo.conf` (adjust paths):

```ini
[options]
addons_path = /path/to/calerp/addons,/opt/oca/account-budgeting,/opt/oca/account-financial-reporting,...(every folder in /opt/oca)...,/opt/odoo19/addons,/opt/odoo19/odoo/addons
db_host = localhost
db_user = odoo
db_password = <password>
without_demo = True
```

Then install:

```bash
/opt/venv/bin/python /opt/odoo19/odoo-bin -c odoo.conf -d calerp -i calerp --stop-after-init
/opt/venv/bin/python /opt/odoo19/odoo-bin -c odoo.conf -d calerp
```

### Running the tests

```bash
/opt/venv/bin/python /opt/odoo19/odoo-bin -c odoo.conf -d calerp_test -i calerp \
    --test-enable --stop-after-init --http-port=8070 \
    --test-tags /calerp,/calerp_base,/calerp_dashboard,/calerp_approvals,/calerp_supplier_scorecard,/calerp_contracts,/calerp_quality_management,/calerp_treasury,/calerp_equity_register,/calerp_party_items
```

Use a throwaway database: the tests run in transactions that are rolled back, but installing creates the database.

## Updating OCA pins

`deploy/fetch_oca.sh --update /opt/oca` moves every OCA repository to the latest 19.0 commit and rewrites `deploy/oca-repos.txt`. Run the full test suite on a copy of production before deploying new pins.
