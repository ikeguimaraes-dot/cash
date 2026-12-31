from pathlib import Path
from secrets import token_urlsafe

folder = Path('.local')
folder.mkdir(mode=0o700, exist_ok=True)
for name in ['postgres', 'db', 'admin', 'master']:
    path = folder / name
    if not path.exists():
        with path.open('x') as f:
            f.write(token_urlsafe(24) + '\n')

def secret(name):
    return (folder / name).read_text().strip()

(folder / 'odoo.conf').write_text(f"""[options]
admin_passwd = {secret('master')}
db_host = db
db_port = 5432
db_user = cash
db_password = {secret('db')}
db_name = cash_piloto
dbfilter = ^cash_piloto$
list_db = False
addons_path = /mnt/extra-addons
data_dir = /var/lib/odoo
max_cron_threads = 0
""")
