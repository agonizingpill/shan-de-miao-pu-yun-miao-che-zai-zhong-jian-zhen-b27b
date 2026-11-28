from fastapi import APIRouter, Depends

from core.auth import actor, allow
from core.audit import record
from core.db import transaction
from domain import pad_orders_service as service
from domain.pad_schemas import OrderRef, SubmitOrder

router = APIRouter()


@router.get('/pad_orders')
def list_pad_orders(user=Depends(actor)):
    with transaction() as conn:
        return service.list_orders(conn)


@router.get('/pad_orders/purchase')
def purchase_pad_orders(user=Depends(actor)):
    with transaction() as conn:
        return service.purchase_view(conn)


@router.post('/pad_orders/submit')
def submit_pad_order(data: SubmitOrder, user=Depends(actor)):
    allow(user, ('operator', 'reviewer'))
    with transaction() as conn:
        output = service.submit_order(conn, user, data)
        record(conn, user, 'pad_orders.submit')
        return output


@router.post('/pad_orders/accept')
def accept_pad_order(data: OrderRef, user=Depends(actor)):
    allow(user, ('reviewer',))
    with transaction() as conn:
        output = service.accept_order(conn, user, data)
        record(conn, user, 'pad_orders.accept')
        return output
