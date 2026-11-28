from sqlalchemy import Boolean, CheckConstraint, Column, Float, String, Table

from core.db import metadata


pad_readings = Table('pad_readings', metadata,
    Column('code', String(64), primary_key=True),
    Column('route', String(160), nullable=False),
    Column('rack_type', String(160), nullable=False),
    Column('stage', String(16), nullable=False),
    Column('load_kg', Float, nullable=False),
    Column('rms', Float, nullable=False),
    Column('sensor_ref', String(160), nullable=False, unique=True),
    Column('verified', Boolean, nullable=False),
    Column('withdrawn', Boolean, nullable=False),
    Column('accepted_order', String(64), nullable=True),
    CheckConstraint("stage IN ('装前','装后')"),
    CheckConstraint('load_kg > 0'),
    CheckConstraint('rms >= 0'),
)
