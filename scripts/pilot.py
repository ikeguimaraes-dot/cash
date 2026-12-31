"""Verifica o ambiente local. --seed inclui dados fictícios do restaurante."""
from pathlib import Path
import sys
from xmlrpc.client import ServerProxy

url = 'http://127.0.0.1:8069/xmlrpc/2/'
db = 'cash_piloto'
password = (Path(__file__).resolve().parents[1] / '.local/admin').read_text().strip()
common = ServerProxy(url + 'common')
print(common.version()['server_version'])
uid = common.authenticate(db, 'admin', password, {})
if not uid:
    raise SystemExit('Falha de autenticação')
api = ServerProxy(url + 'object')

def call(model, method, *args, **kwargs):
    return api.execute_kw(db, uid, password, model, method, list(args), kwargs)

def rows(model, fields, domain=None):
    return call(model, 'search_read', domain or [], fields=fields.split(), limit=20)

modules = 'pos_restaurant point_of_sale stock purchase_stock account l10n_br'.split()
installed = rows('ir.module.module', 'name state', [('name', 'in', modules)])
print(installed)
print(rows('res.users', 'lang tz', [('id', '=', uid)]))
print(rows('res.company', 'name country_id currency_id'))
fields = 'name module_pos_restaurant floor_ids payment_method_ids iface_splitbill'
configs = rows('pos.config', fields)
print(configs)
if '--seed' in sys.argv:
    if not configs:
        call('pos.config', 'create', {'name': 'Bar e Restaurante • Piloto', 'module_pos_restaurant': True})
        configs = rows('pos.config', fields)
    if len(configs) != 1 or not configs[0]['module_pos_restaurant']:
        raise SystemExit('Confira a configuração dos caixas antes de criar as mesas')
    floor = configs[0]['floor_ids'][0]
    for i in range(1, 7):
        if not rows('restaurant.table', 'id', [('floor_id', '=', floor), ('table_number', '=', i)]):
            call('restaurant.table', 'create', dict(floor_id=floor, table_number=i, seats=4,
                 position_h=100+180*((i-1)%3), position_v=100+180*((i-1)//3), width=130, height=130))
    for group, items in [('Bebidas', [('Água mineral', 5), ('Suco de laranja', 12), ('Chopp', 10)]),
                         ('Cozinha', [('Batata frita', 28), ('Hambúrguer', 35), ('Pudim', 14)])]:
        cats = rows('pos.category', 'id', [('name', '=', group)])
        cat = cats[0]['id'] if cats else call('pos.category', 'create', {'name': group})
        for name, price in items:
            if not rows('product.template', 'id', [('name', '=', name)]):
                call('product.template', 'create', dict(name=name, list_price=price, available_in_pos=True,
                     pos_categ_ids=[[6, 0, [cat]]], taxes_id=[[5, 0, 0]]))
print(rows('restaurant.table', 'table_number seats'))
print(rows('pos.payment.method', 'name'))
print(rows('product.product', 'name list_price', [('available_in_pos', '=', True)]))
print('Pedidos:', call('pos.order', 'search_count', []), 'Sessões:', call('pos.session', 'search_count', []))
from urllib.request import urlopen
with urlopen('http://127.0.0.1:8069/web/login', timeout=20) as response:
    assert b'name="login"' in response.read()
    print('Login HTTP', response.status)
