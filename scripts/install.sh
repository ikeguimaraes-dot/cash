#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 scripts/config.py
docker compose up -d --wait db
sql() {
  docker compose exec -T db psql -X -v ON_ERROR_STOP=1 -U postgres "$@"
}
if [[ "$(sql -Atc "SELECT 1 FROM pg_database WHERE datname='cash_piloto'")" == 1 ]]; then
  echo 'Base existente. Instalação interrompida para preservar os dados.'
  exit 1
fi
sql <<SQL
CREATE ROLE cash LOGIN PASSWORD '$(cat .local/db)';
CREATE DATABASE cash_piloto OWNER cash;
SQL
run_odoo() {
  docker compose run --rm --no-deps -T odoo "$@" -c /etc/odoo/odoo.conf -d cash_piloto --no-http --log-level=warn
}
run_odoo -i base --load-language=pt_BR --without-demo=all --stop-after-init
{
  printf "password = '%s'\n" "$(cat .local/admin)"
  cat <<'PY'
br = env.ref('base.br')
env.company.write({'name': 'Restaurante Piloto', 'country_id': br.id, 'currency_id': br.currency_id.id})
env.ref('base.user_admin').write({'password': password, 'lang': 'pt_BR', 'tz': 'America/Sao_Paulo'})
env.cr.commit()
PY
} | run_odoo shell
run_odoo -i pos_restaurant,purchase_stock,account --without-demo=all --stop-after-init
docker compose up -d odoo
