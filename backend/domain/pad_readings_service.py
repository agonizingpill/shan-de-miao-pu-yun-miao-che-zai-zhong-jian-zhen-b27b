from sqlalchemy import select

from core.records import get, insert, need, update
from domain.pad_orders_model import pad_order_readings, pad_orders
from domain.pad_readings_model import pad_readings


def linked_orders(conn, reading_code):
    return [dict(row) for row in conn.execute(
        select(pad_orders).join(pad_order_readings,
            pad_order_readings.c.order_code == pad_orders.c.code)
        .where(pad_order_readings.c.reading_code == reading_code)
        .order_by(pad_orders.c.code)).mappings()]


def record_reading(conn, user, data):
    from domain.haul_rules import rack_family, route_name
    need(data.stage in ('装前', '装后'), '试装阶段只能是装前或装后')
    need(0 < data.load_kg <= 400 and 0 <= data.rms <= 3, '数值超出台架录入范围')
    need(data.sensor_ref.startswith('SENS-'), '缺试车仪器记录号')
    payload = data.model_dump() | {'route': route_name(data.route),
        'rack_type': rack_family(data.rack_type)}
    return insert(conn, pad_readings, **payload, verified=False,
                  withdrawn=False, accepted_order=None)


def verify_reading(conn, user, data):
    row = get(conn, pad_readings, data.reading, lock=True)
    need(not row['withdrawn'], '该读数已由复核员撤回，不能再复核')
    need(not row['verified'], '该试装读数已复核')
    return update(conn, pad_readings, data.reading, verified=True)


def withdraw_reading(conn, user, data):
    from domain.pad_orders_service import void_accepted_order
    # Lock in the same order→reading sequence accept_order uses so concurrent
    # withdrawal and acceptance cannot deadlock on Postgres row locks.
    orders = [get(conn, pad_orders, order['code'], lock=True)
              for order in linked_orders(conn, data.reading)]
    row = get(conn, pad_readings, data.reading, lock=True)
    # Retrying a withdrawal must not reverse an already-reversed payable twice.
    if row['withdrawn']:
        return {'reading': row, 'already_withdrawn': True,
                'returned': [], 'voided': [], 'reversed': []}
    update(conn, pad_readings, data.reading, withdrawn=True)
    returned, voided, reversed_payable = [], [], []
    for order in orders:
        if order['stage'] == '待验收':
            update(conn, pad_orders, order['code'], stage='已退回')
            returned.append(order['code'])
        elif order['stage'] == '已验收':
            if void_accepted_order(conn, order, data.reading):
                reversed_payable.append(order['code'])
            voided.append(order['code'])
    return {'reading': get(conn, pad_readings, data.reading),
            'already_withdrawn': False, 'returned': returned,
            'voided': voided, 'reversed': reversed_payable}
