#!/bin/bash
set -eu
docker compose exec -T odoo odoo shell -c /etc/odoo/odoo.conf -d cash_piloto --no-http --log-level=error < scripts/test_sale.py
