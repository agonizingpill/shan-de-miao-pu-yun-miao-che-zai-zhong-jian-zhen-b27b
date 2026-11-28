from fastapi import APIRouter, Depends

from core.auth import actor, allow
from core.audit import record
from core.db import transaction
from core.records import scan
from domain import pad_readings_service as service
from domain.pad_readings_model import pad_readings
from domain.pad_schemas import RecordReading, VerifyReading, WithdrawReading

router = APIRouter()


@router.get('/pad_readings')
def list_pad_readings(user=Depends(actor)):
    with transaction() as conn:
        return scan(conn, pad_readings)


@router.post('/pad_readings/record')
def record_pad_reading(data: RecordReading, user=Depends(actor)):
    allow(user, ('operator', 'reviewer'))
    with transaction() as conn:
        output = service.record_reading(conn, user, data)
        record(conn, user, 'pad_readings.record')
        return output


@router.post('/pad_readings/verify')
def verify_pad_reading(data: VerifyReading, user=Depends(actor)):
    allow(user, ('reviewer',))
    with transaction() as conn:
        output = service.verify_reading(conn, user, data)
        record(conn, user, 'pad_readings.verify')
        return output


@router.post('/pad_readings/withdraw')
def withdraw_pad_reading(data: WithdrawReading, user=Depends(actor)):
    allow(user, ('reviewer',))
    with transaction() as conn:
        output = service.withdraw_reading(conn, user, data)
        record(conn, user, 'pad_readings.withdraw')
        return output
