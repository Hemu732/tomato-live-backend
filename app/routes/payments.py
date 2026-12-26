
import os
import json
import hmac
import hashlib
import time

from decimal import Decimal

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.order import Order
from app.models.payment_event import PaymentEvent


router = APIRouter(
    prefix="/api/payments",
    tags=["Payments"]
)


@router.post("/webhook")
async def payment_webhook(
    request: Request,
    x_signature: str = Header(default=None, alias="X-Signature"),
    db: Session = Depends(get_db)
):
    secret = os.getenv("PAYMENT_WEBHOOK_SECRET")

    if not secret:
        raise HTTPException(
            status_code=500,
            detail="Payment webhook secret is not configured"
        )

    if not x_signature:
        raise HTTPException(
            status_code=401,
            detail="Missing payment signature"
        )

    try:
        signature_parts = dict(
            part.split("=", 1)
            for part in x_signature.split(",")
        )

        timestamp = signature_parts["t"]
        received_signature = signature_parts["v1"]

        timestamp_int = int(timestamp)

    except (ValueError, KeyError):
        raise HTTPException(
            status_code=401,
            detail="Invalid payment signature format"
        )

    if abs(time.time() - timestamp_int) > 300:
        raise HTTPException(
            status_code=401,
            detail="Payment signature timestamp expired"
        )

    payload = await request.body()

    signed_payload = timestamp.encode() + b"." + payload

    expected_signature = hmac.new(
        secret.encode(),
        signed_payload,
        hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(
        expected_signature,
        received_signature
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid payment signature"
        )

    try:
        event = json.loads(payload)
    except json.JSONDecodeError:
        raise HTTPException(
            status_code=400,
            detail="Invalid webhook JSON"
        )

    event_id = event.get("id")
    event_type = event.get("type")
    data = event.get("data", {})

    if not event_id or not event_type:
        raise HTTPException(
            status_code=400,
            detail="Missing payment event details"
        )

    if event_type != "payment.succeeded":
        return {
            "message": "Payment event ignored",
            "event_id": event_id
        }

    order_id = data.get("order_id")
    amount = data.get("amount")

    if not order_id or amount is None:
        raise HTTPException(
            status_code=400,
            detail="Missing order ID or payment amount"
        )

    try:
        payment_amount = Decimal(str(amount))
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Invalid payment amount"
        )

    if not payment_amount.is_finite() or payment_amount < 0:
        raise HTTPException(
            status_code=400,
            detail="Invalid payment amount"
        )

    existing_event = db.query(PaymentEvent).filter(
        PaymentEvent.event_id == event_id
    ).first()

    if existing_event:
        if (
            existing_event.order_id != order_id
            or existing_event.event_type != event_type
            or existing_event.amount != payment_amount
        ):
            raise HTTPException(
                status_code=409,
                detail="Payment event ID was already used with different data"
            )

        return {
            "message": "Payment event already processed",
            "event_id": event_id,
            "payment_status": "SUCCEEDED"
        }

    order = db.query(Order).filter(
        Order.order_id == order_id
    ).with_for_update().first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    if payment_amount != Decimal(str(order.total)):
        raise HTTPException(
            status_code=400,
            detail="Payment amount does not match order total"
        )

    if order.payment_status == "SUCCEEDED":
        raise HTTPException(
            status_code=409,
            detail="Order already has a successful payment"
        )

    if order.status != "PLACED":
        raise HTTPException(
            status_code=409,
            detail="Order is not eligible for payment"
        )

    payment_event = PaymentEvent(
        event_id=event_id,
        order_id=order_id,
        event_type=event_type,
        amount=payment_amount
    )

    try:
        db.add(payment_event)
        order.payment_status = "SUCCEEDED"
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Payment event could not be processed"
        )

    return {
        "message": "Payment processed successfully",
        "event_id": event_id,
        "order_id": order_id,
        "payment_status": order.payment_status
    }
