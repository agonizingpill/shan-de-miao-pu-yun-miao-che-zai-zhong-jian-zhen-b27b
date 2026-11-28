"""In-process checks for the damping-pad trial acceptance rules.

Run from backend/: python3 -m pytest tests/test_pad_flow.py -q
(or directly: python3 tests/test_pad_flow.py)
"""
import os

os.environ.setdefault('DATABASE_URL', 'sqlite://')
os.environ.setdefault('REDIS_URL', 'redis://localhost:6379/0')
os.environ.setdefault('JWT_SECRET', 'test')
os.environ.setdefault('SEED_DEMO', 'false')

from fastapi import HTTPException
from sqlalchemy import create_engine

import core.db as db
import domain.routes  # noqa: F401 - registers tables
from domain import pad_orders_service as orders
from domain import pad_readings_service as readings
from domain.pad_schemas import (OrderRef, RecordReading, SubmitOrder,
                                VerifyReading, WithdrawReading)


def fresh_conn():
    engine = create_engine('sqlite://')
    db.metadata.create_all(engine)
    return engine.connect()


def reading(code, stage, load, rms, route='EAST-REEF', rack='横抽盘架', sensor=None):
    return RecordReading(code=code, route=route, rack_type=rack, stage=stage,
                         load_kg=load, rms=rms, sensor_ref=sensor or ('SENS-' + code))


def add_verified(conn, *rows):
    for row in rows:
        readings.record_reading(conn, None, row)
        readings.verify_reading(conn, None, VerifyReading(reading=row.code))


def submit(conn, code, before, after, route='EAST-REEF', rack='横抽盘架'):
    return orders.submit_order(conn, None, SubmitOrder(
        code=code, supplier='SUP-1', batch='BATCH-1', route=route,
        rack_type=rack, before=before, after=after))


def expect_conflict(fn, needle):
    try:
        fn()
    except HTTPException as exc:
        assert exc.status_code == 409, exc
        assert needle in exc.detail, exc.detail
        return
    raise AssertionError('expected conflict: ' + needle)


GOOD_BEFORE = [('B1', 50, .50), ('B2', 70, .70), ('B3', 90, .90),
               ('B4', 110, 1.10), ('B5', 130, 1.30)]
GOOD_AFTER = [('A1', 60, .48), ('A2', 80, .64), ('A3', 100, .80),
              ('A4', 120, .96), ('A5', 140, 1.12)]


def test_accept_records_payable_and_blocks_second_order():
    conn = fresh_conn()
    add_verified(conn, *[reading(c, '装前', l, r) for c, l, r in GOOD_BEFORE])
    add_verified(conn, *[reading(c, '装后', l, r) for c, l, r in GOOD_AFTER])
    before = [c for c, _, _ in GOOD_BEFORE]
    after = [c for c, _, _ in GOOD_AFTER]
    submit(conn, 'O1', before[:3], after[:3])
    submit(conn, 'O2', before[2:], after[2:])  # overlaps on B3 / A3
    accepted = orders.accept_order(conn, None, OrderRef(order='O1'))
    assert accepted['stage'] == '已验收'
    assert accepted['payable_state'] == '已记应付'
    assert accepted['min_reduction'] >= .10
    expect_conflict(lambda: orders.accept_order(conn, None, OrderRef(order='O2')),
                    '已供另一单验收')


def test_shared_reading_goes_to_first_acceptance_not_submission():
    conn = fresh_conn()
    add_verified(conn, *[reading(c, '装前', l, r) for c, l, r in GOOD_BEFORE])
    add_verified(conn, *[reading(c, '装后', l, r) for c, l, r in GOOD_AFTER])
    before = [c for c, _, _ in GOOD_BEFORE]
    after = [c for c, _, _ in GOOD_AFTER]
    submit(conn, 'LATE', before[:4], after[:4])
    submit(conn, 'EARLY', before[1:5], after[1:5])
    orders.accept_order(conn, None, OrderRef(order='EARLY'))
    expect_conflict(lambda: orders.accept_order(conn, None, OrderRef(order='LATE')),
                    '另一单')


def test_insufficient_reduction_is_refused():
    conn = fresh_conn()
    add_verified(conn, *[reading(c, '装前', l, r) for c, l, r in GOOD_BEFORE])
    # only 5% reduction everywhere
    after = [('A1', 60, .57), ('A2', 80, .76), ('A3', 100, .95),
             ('A4', 120, 1.14), ('A5', 140, 1.33)]
    add_verified(conn, *[reading(c, '装后', l, r) for c, l, r in after])
    submit(conn, 'WEAK', [c for c, _, _ in GOOD_BEFORE],
           [c for c, _, _ in after])
    expect_conflict(lambda: orders.accept_order(conn, None, OrderRef(order='WEAK')),
                    '一成')


def test_no_overlap_refused():
    conn = fresh_conn()
    add_verified(conn, *[reading(c, '装前', l, r) for c, l, r in GOOD_BEFORE])
    far = [('F1', 200, 1.6), ('F2', 220, 1.7), ('F3', 240, 1.8)]
    add_verified(conn, *[reading(c, '装后', l, r) for c, l, r in far])
    submit(conn, 'GAP', [c for c, _, _ in GOOD_BEFORE], [c for c, _, _ in far])
    expect_conflict(lambda: orders.accept_order(conn, None, OrderRef(order='GAP')),
                    '没有重叠段')


def test_withdraw_reading_returns_pending_and_voids_accepted():
    conn = fresh_conn()
    add_verified(conn, *[reading(c, '装前', l, r) for c, l, r in GOOD_BEFORE])
    add_verified(conn, *[reading(c, '装后', l, r) for c, l, r in GOOD_AFTER])
    before = [c for c, _, _ in GOOD_BEFORE]
    after = [c for c, _, _ in GOOD_AFTER]
    submit(conn, 'PEND', before[:3], after[:3])
    result = readings.withdraw_reading(conn, None, WithdrawReading(reading='B1'))
    assert result['returned'] == ['PEND']

    add_verified(conn, reading('B1b', '装前', 50, .50))
    before2 = ['B1b'] + before[1:]
    submit(conn, 'DONE', before2, after)
    orders.accept_order(conn, None, OrderRef(order='DONE'))
    withdraw = readings.withdraw_reading(conn, None, WithdrawReading(reading='A2'))
    assert withdraw['voided'] == ['DONE']
    assert withdraw['reversed'] == ['DONE']
    state = orders.get(conn, orders.pad_orders, 'DONE')
    assert state['stage'] == '已作废'
    assert state['payable_state'] == '已冲回'


def test_repeated_withdrawal_does_not_double_reverse():
    conn = fresh_conn()
    add_verified(conn, *[reading(c, '装前', l, r) for c, l, r in GOOD_BEFORE])
    add_verified(conn, *[reading(c, '装后', l, r) for c, l, r in GOOD_AFTER])
    submit(conn, 'DONE', [c for c, _, _ in GOOD_BEFORE],
           [c for c, _, _ in GOOD_AFTER])
    orders.accept_order(conn, None, OrderRef(order='DONE'))
    first = readings.withdraw_reading(conn, None, WithdrawReading(reading='B2'))
    second = readings.withdraw_reading(conn, None, WithdrawReading(reading='B2'))
    assert first['reversed'] == ['DONE']
    assert second['already_withdrawn'] is True
    assert second['reversed'] == []
    state = orders.get(conn, orders.pad_orders, 'DONE')
    assert state['payable_state'] == '已冲回'
    assert state['reversal_note'].count('冲回') == 1


def test_withdrawn_reading_cannot_reverify_or_feed_new_order():
    conn = fresh_conn()
    add_verified(conn, *[reading(c, '装前', l, r) for c, l, r in GOOD_BEFORE])
    add_verified(conn, *[reading(c, '装后', l, r) for c, l, r in GOOD_AFTER])
    readings.withdraw_reading(conn, None, WithdrawReading(reading='B1'))
    expect_conflict(lambda: readings.verify_reading(conn, None, VerifyReading(reading='B1')),
                    '撤回')
    expect_conflict(
        lambda: submit(conn, 'NEW', ['B1', 'B2'], ['A1', 'A2']), '撤回')


def test_route_or_rack_mismatch_refused():
    conn = fresh_conn()
    add_verified(conn, *[reading(c, '装前', l, r) for c, l, r in GOOD_BEFORE])
    add_verified(conn, *[reading(c, '装后', l, r) for c, l, r in GOOD_AFTER])
    expect_conflict(
        lambda: submit(conn, 'WRONG', ['B1', 'B2'], ['A1', 'A2'],
                       route='WEST-GRAVEL'), '路线或架型')


def test_reduction_must_hold_at_every_point_in_overlap():
    # A 12% reduction at low load that fades to 4% at the top of the overlap:
    # the endpoint with the smallest share fails even though the mean is >10%.
    conn = fresh_conn()
    add_verified(conn, *[reading(c, '装前', l, r) for c, l, r in GOOD_BEFORE])
    after = [('A1', 60, .44), ('A2', 80, .62), ('A3', 100, .86),
             ('A4', 120, 1.10), ('A5', 140, 1.34)]
    add_verified(conn, *[reading(c, '装后', l, r) for c, l, r in after])
    submit(conn, 'FADE', [c for c, _, _ in GOOD_BEFORE], [c for c, _, _ in after])
    expect_conflict(lambda: orders.accept_order(conn, None, OrderRef(order='FADE')),
                    '一成')


if __name__ == '__main__':
    for name, fn in list(globals().items()):
        if name.startswith('test_') and callable(fn):
            fn()
            print('ok', name)
