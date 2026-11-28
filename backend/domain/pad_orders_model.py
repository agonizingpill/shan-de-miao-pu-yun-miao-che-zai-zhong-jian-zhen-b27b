from sqlalchemy import CheckConstraint, Column, Float, Integer, String, Table

from core.db import metadata


pad_orders = Table('pad_orders', metadata,
    Column('code', String(64), primary_key=True),
    Column('supplier', String(160), nullable=False),
    Column('batch', String(160), nullable=False),
    Column('route', String(160), nullable=False),
    Column('rack_type', String(160), nullable=False),
    Column('stage', String(160), nullable=False),
    Column('min_reduction', Float, nullable=True),
    Column('overlap_span', String(160), nullable=True),
    Column('before_count', Integer, nullable=True),
    Column('after_count', Integer, nullable=True),
    Column('payable_state', String(160), nullable=False),
    Column('reversal_note', String(160), nullable=True),
    CheckConstraint("stage IN ('待验收','已退回','已验收','已作废')"),
    CheckConstraint("payable_state IN ('未记应付','已记应付','已冲回')"),
)


# Pending orders may reference a reading that another pending order also
# references; exclusivity is settled at acceptance through the single
# ``pad_readings.accepted_order`` slot, taken under a row lock.
pad_order_readings = Table('pad_order_readings', metadata,
    Column('order_code', String(64), primary_key=True),
    Column('reading_code', String(64), primary_key=True),
    Column('side', String(16), nullable=False),
    CheckConstraint("side IN ('装前','装后')"),
)
