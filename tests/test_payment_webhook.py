
import os
import json
import time
import hmac
import hashlib
import uuid

from datetime import datetime, timedelta, timezone

from dotenv import load_dotenv
from fastapi.testclient import TestClient

from app.main import app
from app.auth.security import create_access_token
from app.database import SessionLocal
from app.models.order import Order
from app.models.rider_offer import RiderOffer


load_dotenv()

client = TestClient(app)


def auth_headers(user_id, role):
    token = create_access_token(
        str(user_id),
        role
    )

    return {
        "Authorization": f"Bearer {token}"
    }


def test_duplicate_payment_webhook():
    secret = os.getenv("PAYMENT_WEBHOOK_SECRET")
    assert secret

    order_response = client.post(
        "/api/orders/",
        headers=auth_headers(901, "customer"),
        json={
            "customer_id": 901,
            "restaurant_id": 901,
            "items": [
                {
                    "item_name": "Duplicate Payment Test",
                    "quantity": 1,
                    "unit_price": 100
                }
            ]
        }
    )

    assert order_response.status_code == 200

    order_id = order_response.json()["order"]["order_id"]

    event = {
        "id": "evt_" + uuid.uuid4().hex,
        "type": "payment.succeeded",
        "data": {
            "order_id": order_id,
            "amount": 100
        }
    }

    payload = json.dumps(
        event,
        separators=(",", ":")
    ).encode()

    timestamp = str(int(time.time()))

    signed_payload = timestamp.encode() + b"." + payload

    signature = hmac.new(
        secret.encode(),
        signed_payload,
        hashlib.sha256
    ).hexdigest()

    headers = {
        "Content-Type": "application/json",
        "X-Signature": f"t={timestamp},v1={signature}"
    }

    first_response = client.post(
        "/api/payments/webhook",
        content=payload,
        headers=headers
    )

    assert first_response.status_code == 200
    assert first_response.json()["payment_status"] == "SUCCEEDED"

    second_response = client.post(
        "/api/payments/webhook",
        content=payload,
        headers=headers
    )

    assert second_response.status_code == 200
    assert second_response.json()["message"] == "Payment event already processed"


def test_rider_cannot_accept_unpaid_order():
    customer_headers = auth_headers(902, "customer")
    admin_headers = auth_headers(1, "admin")

    order_response = client.post(
        "/api/orders/",
        headers=customer_headers,
        json={
            "customer_id": 902,
            "restaurant_id": 902,
            "items": [
                {
                    "item_name": "Unpaid Rider Test",
                    "quantity": 1,
                    "unit_price": 100
                }
            ]
        }
    )

    assert order_response.status_code == 200

    order_id = order_response.json()["order"]["order_id"]

    partner_response = client.post(
        "/api/delivery-partners/",
        headers=admin_headers,
        json={
            "name": "Unpaid Test Rider",
            "phone": "9" + str(uuid.uuid4().int)[-9:],
            "vehicle_number": "UNPAID-" + uuid.uuid4().hex[:6].upper()
        }
    )

    assert partner_response.status_code == 200

    rider_id = partner_response.json()["partner"]["partner_id"]

    db = SessionLocal()

    try:
        order = db.query(Order).filter(
            Order.order_id == order_id
        ).first()

        order.status = "READY"

        offer = RiderOffer(
            offer_id=str(uuid.uuid4()),
            order_id=order_id,
            rider_id=rider_id,
            status="PENDING",
            expires_at=datetime.now(timezone.utc) + timedelta(seconds=30)
        )

        db.add(offer)
        db.commit()
        db.refresh(offer)

        offer_id = offer.offer_id

    finally:
        db.close()

    response = client.post(
        f"/api/riders/{rider_id}/offers/{offer_id}/accept",
        headers=auth_headers(rider_id, "rider")
    )

    assert response.status_code == 409
    assert response.json()["detail"] == (
        "Payment must be successful before rider acceptance"
    )

def test_successful_rider_offer_acceptance_keeps_order_ready():
    secret = os.getenv("PAYMENT_WEBHOOK_SECRET")
    assert secret

    customer_headers = auth_headers(903, "customer")
    admin_headers = auth_headers(1, "admin")

    order_response = client.post(
        "/api/orders/",
        headers=customer_headers,
        json={
            "customer_id": 903,
            "restaurant_id": 903,
            "items": [
                {
                    "item_name": "Successful Rider Test",
                    "quantity": 1,
                    "unit_price": 100
                }
            ]
        }
    )

    assert order_response.status_code == 200

    order_id = order_response.json()["order"]["order_id"]

    event = {
        "id": "evt_" + uuid.uuid4().hex,
        "type": "payment.succeeded",
        "data": {
            "order_id": order_id,
            "amount": 100
        }
    }

    payload = json.dumps(
        event,
        separators=(",", ":")
    ).encode()

    timestamp = str(int(time.time()))

    signature = hmac.new(
        secret.encode(),
        timestamp.encode() + b"." + payload,
        hashlib.sha256
    ).hexdigest()

    payment_response = client.post(
        "/api/payments/webhook",
        content=payload,
        headers={
            "Content-Type": "application/json",
            "X-Signature": f"t={timestamp},v1={signature}"
        }
    )

    assert payment_response.status_code == 200

    partner_response = client.post(
        "/api/delivery-partners/",
        headers=admin_headers,
        json={
            "name": "Successful Acceptance Rider",
            "phone": "9" + str(uuid.uuid4().int)[-9:],
            "vehicle_number": "SUCCESS-" + uuid.uuid4().hex[:6].upper()
        }
    )

    assert partner_response.status_code == 200

    rider_id = partner_response.json()["partner"]["partner_id"]

    db = SessionLocal()

    try:
        order = db.query(Order).filter(
            Order.order_id == order_id
        ).first()

        order.status = "READY"

        offer = RiderOffer(
            offer_id=str(uuid.uuid4()),
            order_id=order_id,
            rider_id=rider_id,
            status="PENDING",
            expires_at=datetime.now(timezone.utc) + timedelta(seconds=30)
        )

        db.add(offer)
        db.commit()
        db.refresh(offer)

        offer_id = offer.offer_id

    finally:
        db.close()

    response = client.post(
        f"/api/riders/{rider_id}/offers/{offer_id}/accept",
        headers=auth_headers(rider_id, "rider")
    )

    assert response.status_code == 200
    assert response.json()["order_status"] == "READY"
    assert response.json()["message"] == "Offer accepted successfully"

    db = SessionLocal()

    try:
        updated_order = db.query(Order).filter(
            Order.order_id == order_id
        ).first()

        updated_offer = db.query(RiderOffer).filter(
            RiderOffer.offer_id == offer_id
        ).first()

        assert updated_order.status == "READY"
        assert updated_order.delivery_partner_id == rider_id
        assert updated_offer.status == "ACCEPTED"

    finally:
        db.close()
