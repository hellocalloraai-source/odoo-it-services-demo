# CalERP by Callora: Odoo 19 Community + pinned OCA modules + CalERP addons.
# Build from the calerp/ folder:   docker build -f deploy/Dockerfile -t calerp:latest .
FROM odoo:19.0

USER root
RUN apt-get update \
    && apt-get install -y --no-install-recommends git ca-certificates gettext-base \
    && rm -rf /var/lib/apt/lists/*

COPY deploy/requirements.txt /tmp/calerp-requirements.txt
RUN pip3 install --no-cache-dir --break-system-packages -r /tmp/calerp-requirements.txt \
    || pip3 install --no-cache-dir -r /tmp/calerp-requirements.txt

COPY deploy/oca-repos.txt deploy/fetch_oca.sh /opt/calerp-deploy/
RUN /opt/calerp-deploy/fetch_oca.sh /opt/oca && find /opt/oca -name .git -prune -exec rm -rf {} + \
    && chown -R odoo:odoo /opt/oca

COPY addons /opt/calerp/addons
COPY deploy/odoo.conf.template /etc/odoo/odoo.conf.template
COPY deploy/calerp-entrypoint.sh /usr/local/bin/calerp-entrypoint.sh
RUN chmod +x /usr/local/bin/calerp-entrypoint.sh \
    && chown -R odoo:odoo /opt/calerp /etc/odoo

USER odoo
ENTRYPOINT ["/usr/local/bin/calerp-entrypoint.sh"]
CMD ["odoo"]
