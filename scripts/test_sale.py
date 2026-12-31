"""Executar pelo odoo shell somente no piloto, sem commit."""
assert env.cr.dbname == 'cash_piloto'
config = env['pos.config'].search([('module_pos_restaurant', '=', True)]).ensure_one()
assert not config.current_session_id and config.iface_splitbill
cash = config.payment_method_ids.filtered('is_cash_count').ensure_one()
product = env['product.product'].search([('name', '=', 'Água mineral')]).ensure_one()
table = config.floor_ids.table_ids.filtered(lambda t: t.table_number == 2).ensure_one()
try:
    session = env['pos.session'].create({'config_id': config.id})
    if session.state == 'opening_control':
        session.set_opening_control(0, 'Piloto')
    assert session.state == 'opened', session.state
    order = env['pos.order'].create({
        'session_id': session.id, 'table_id': table.id, 'company_id': config.company_id.id,
        'amount_tax': 0, 'amount_total': 10, 'amount_paid': 0, 'amount_return': 0,
        'lines': [(0, 0, {'product_id': product.id, 'qty': 2, 'price_unit': 5,
                          'price_subtotal': 10, 'price_subtotal_incl': 10})],
    })
    order.add_payment({'amount': 10, 'payment_method_id': cash.id, 'pos_order_id': order.id})
    order.action_pos_order_paid()
    assert order.state == 'paid'
    session.cash_register_balance_end_real = 10
    session.action_pos_session_closing_control()
    if session.state == 'closing_control':
        session.action_pos_session_close()
    assert session.state == 'closed' and session.move_id.state == 'posted', session.state
    print('OK: mesa 2, R$ 10 em dinheiro, sessão fechada e lançamento confirmado')
finally:
    env.cr.rollback()
