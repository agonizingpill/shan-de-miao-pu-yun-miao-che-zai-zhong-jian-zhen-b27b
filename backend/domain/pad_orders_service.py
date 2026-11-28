from sqlalchemy import select

from core.records import get, insert, need, scan, update
from domain.haul_rules import rack_family, route_name
from domain.pad_orders_model import pad_order_readings, pad_orders
from domain.pad_readings_model import pad_readings
from domain.pad_rules import trial_reduction


def _usable(conn, code, route, rack, lock=False):
    row = get(conn, pad_readings, code, lock=lock)
    need(row['route'] == route and row['rack_type'] == rack,
         f'读数 {code} 与本单的路线或架型不符')
    need(row['verified'], f'读数 {code} 尚未复核')
    need(not row['withdrawn'], f'读数 {code} 已被复核员撤回')
    need(row['accepted_order'] is None, f'读数 {code} 已供另一单验收')
    return row


def submit_order(conn, user, data):
    route, rack = route_name(data.route), rack_family(data.rack_type)
    need(not set(data.before) & set(data.after), '装前装后读数不能重复使用')
    before = list(dict.fromkeys(data.before))
    after = list(dict.fromkeys(data.after))
    need(len(before) >= 2 and len(after) >= 2, '装前和装后各需至少两条读数')
    for code in before + after:
        _usable(conn, code, route, rack)
    insert(conn, pad_orders, code=data.code, supplier=data.supplier, batch=data.batch,
        route=route, rack_type=rack, stage='待验收', payable_state='未记应付',
        min_reduction=None, overlap_span=None,
        before_count=len(before), after_count=len(after), reversal_note=None)
    for side, codes in (('装前', before), ('装后', after)):
        for code in codes:
            insert(conn, pad_order_readings, order_code=data.code,
                   reading_code=code, side=side)
    return get(conn, pad_orders, data.code)


def _linked(conn, order_code, lock=False):
    query = (select(pad_readings, pad_order_readings.c.side)
        .join(pad_order_readings, pad_order_readings.c.reading_code == pad_readings.c.code)
        .where(pad_order_readings.c.order_code == order_code)
        .order_by(pad_readings.c.code))
    if lock:
        query = query.with_for_update(of=pad_readings)
    return [dict(row) for row in conn.execute(query).mappings()]


def accept_order(conn, user, data):
    # Lock readings before the order (the global lock order also used by
    # withdraw_reading) so concurrent acceptance and withdrawal cannot deadlock.
    rows = _linked(conn, data.order, lock=True)
    order = get(conn, pad_orders, data.order, lock=True)
    need(order['stage'] == '待验收', '本单不在待验收状态')
    need(rows, '本单没有关联的试装读数')
    for row in rows:
        need(row['route'] == order['route'] and row['rack_type'] == order['rack_type'],
             f"读数 {row['code']} 与本单的路线或架型不符")
        need(row['verified'], f"读数 {row['code']} 尚未复核")
        need(not row['withdrawn'], f"读数 {row['code']} 已被复核员撤回")
        # Locking each reading above serialises competing acceptances: the
        # first accepted order takes the slot, the later one is refused.
        need(row['accepted_order'] is None or row['accepted_order'] == data.order,
             f"读数 {row['code']} 已供另一单验收")
    before = [row for row in rows if row['side'] == '装前']
    after = [row for row in rows if row['side'] == '装后']
    need(len(before) >= 2 and len(after) >= 2, '装前和装后各需至少两条读数')
    try:
        metrics = trial_reduction(before, after)
    except ValueError as exc:
        need(False, str(exc))
    need(metrics['meets_ten_percent'], '重叠段内预测降幅未处处达到一成，不能验收')
    for row in rows:
        update(conn, pad_readings, row['code'], accepted_order=data.order)
    return update(conn, pad_orders, data.order, stage='已验收',
        payable_state='已记应付', min_reduction=metrics['min_reduction'],
        overlap_span=metrics['overlap_span'],
        before_count=len(before), after_count=len(after))


def void_accepted_order(conn, order, reading_code):
    """Void an accepted order after one of its readings is withdrawn."""
    changes = {'stage': '已作废'}
    reversed_payable = order['payable_state'] == '已记应付'
    if reversed_payable:
        changes.update(payable_state='已冲回',
            reversal_note=f'复核员撤回读数 {reading_code}，冲回应付')
    update(conn, pad_orders, order['code'], **changes)
    # A voided acceptance no longer holds its sibling readings.
    conn.execute(pad_readings.update()
        .where(pad_readings.c.accepted_order == order['code'])
        .values(accepted_order=None))
    return reversed_payable


def list_orders(conn):
    return scan(conn, pad_orders)


def purchase_view(conn):
    """Purchase page: per order the lowest reduction and payable state."""
    return [{key: row[key] for key in
             ('code', 'supplier', 'batch', 'route', 'stage', 'min_reduction',
              'overlap_span', 'payable_state', 'reversal_note')}
            for row in scan(conn, pad_orders)]
