
import os
import uuid
import json
import time
import hmac
import hashlib

from dotenv import load_dotenv
from fastapi.testclient import TestClient

from app.main import app
from app.auth.security import create_access_token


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


def generate_test_phone():
    return "9" + str(uuid.uuid4().int)[-9:]


def send_payment_success(order_id, amount):
    secret = os.getenv("PAYMENT_WEBHOOK_SECRET")

    if not secret:
        raise ValueError("Payment webhook secret is missing")

    event = {
        "id": "evt_" + uuid.uuid4().hex,
        "type": "payment.succeeded",
        "data": {
            "order_id": order_id,
            "amount": amount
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

    return client.post(
        "/api/payments/webhook",
        content=payload,
        headers={
            "Content-Type": "application/json",
            "X-Signature": f"t={timestamp},v1={signature}"
        }
    )


def test_home():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["status"] == "Running"


def test_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_get_all_orders():
    response = client.get(
        "/api/orders/",
        headers=auth_headers(1, "admin")
    )

    assert response.status_code == 200
    assert "orders" in response.json()


def test_get_all_delivery_partners():
    response = client.get(
        "/api/delivery-partners/",
        headers=auth_headers(1, "admin")
    )

    assert response.status_code == 200
    assert "delivery_partners" in response.json()


def test_create_order():
    response = client.post(
        "/api/orders/",
        headers=auth_headers(888, "customer"),
        json={
            "customer_id": 888,
            "restaurant_id": 888,
            "items": [
                {
                    "item_name": "Automated Test Burger",
                    "quantity": 2
                }
            ]
        }
    )

    assert response.status_code == 200

    data = response.json()["order"]

    assert data["id"]
    assert data["order_id"]
    assert data["id"] == data["order_id"]
    assert data["customer_id"] == 888
    assert data["restaurant_id"] == 888
    assert data["status"] == "PLACED"
    assert data["total_items"] == 2
    assert "total" in data


def test_order_status_workflow():
    create_response = client.post(
        "/api/orders/",
        headers=auth_headers(777, "customer"),
        json={
            "customer_id": 777,
            "restaurant_id": 777,
            "items": [
                {
                    "item_name": "Status Test Pizza",
                    "quantity": 1,
                    "unit_price": 100
                }
            ]
        }
    )

    assert create_response.status_code == 200

    order_id = create_response.json()["order"]["order_id"]

    admin_headers = auth_headers(1, "admin")

    unpaid_response = client.patch(
        f"/api/orders/{order_id}/status",
        headers=admin_headers,
        json={"status": "ACCEPTED"}
    )

    assert unpaid_response.status_code == 400
    assert "Payment must be successful" in unpaid_response.json()["detail"]

    payment_response = send_payment_success(order_id, 100)

    assert payment_response.status_code == 200
    assert payment_response.json()["payment_status"] == "SUCCEEDED"

    valid_response = client.patch(
        f"/api/orders/{order_id}/status",
        headers=admin_headers,
        json={"status": "ACCEPTED"}
    )

    assert valid_response.status_code == 200
    assert valid_response.json()["order"]["status"] == "ACCEPTED"

    invalid_response = client.patch(
        f"/api/orders/{order_id}/status",
        headers=admin_headers,
        json={"status": "DELIVERED"}
    )

    assert invalid_response.status_code == 400


def test_get_missing_order():
    response = client.get(
        "/api/orders/invalid-test-order-id",
        headers=auth_headers(1, "admin")
    )

    assert response.status_code == 404


def test_invalid_order_quantity():
    response = client.post(
        "/api/orders/",
        headers=auth_headers(777, "customer"),
        json={
            "customer_id": 777,
            "restaurant_id": 777,
            "items": [
                {
                    "item_name": "Invalid Pizza",
                    "quantity": 0
                }
            ]
        }
    )

    assert response.status_code == 422


def test_register_delivery_partner():
    phone = generate_test_phone()

    response = client.post(
        "/api/delivery-partners/",
        headers=auth_headers(1, "admin"),
        json={
            "name": "Automated Test Partner",
            "phone": phone,
            "vehicle_number": "AP03TEST123"
        }
    )

    assert response.status_code == 200

    data = response.json()["partner"]

    assert data["name"] == "Automated Test Partner"
    assert data["phone"] == phone
    assert data["is_available"] is True


def test_register_delivery_partner_duplicate_phone():
    phone = generate_test_phone()

    admin_headers = auth_headers(1, "admin")

    first_response = client.post(
        "/api/delivery-partners/",
        headers=admin_headers,
        json={
            "name": "Partner One",
            "phone": phone,
            "vehicle_number": "AP03TEST456"
        }
    )

    assert first_response.status_code == 200

    second_response = client.post(
        "/api/delivery-partners/",
        headers=admin_headers,
        json={
            "name": "Partner Two",
            "phone": phone,
            "vehicle_number": "AP03TEST789"
        }
    )

    assert second_response.status_code == 400


def test_delivery_partner_assignment_and_gps_tracking():
    customer_headers = auth_headers(555, "customer")
    admin_headers = auth_headers(1, "admin")

    order_response = client.post(
        "/api/orders/",
        headers=customer_headers,
        json={
            "customer_id": 555,
            "restaurant_id": 555,
            "items": [
                {
                    "item_name": "Tracking Test Meal",
                    "quantity": 1
                }
            ]
        }
    )

    assert order_response.status_code == 200

    order_id = order_response.json()["order"]["order_id"]

    phone = generate_test_phone()

    partner_response = client.post(
        "/api/delivery-partners/",
        headers=admin_headers,
        json={
            "name": "Tracking Test Partner",
            "phone": phone,
            "vehicle_number": "AP03GPS123"
        }
    )

    assert partner_response.status_code == 200

    partner_id = partner_response.json()["partner"]["partner_id"]

    assignment_response = client.patch(
        f"/api/delivery-partners/{order_id}/assign/{partner_id}",
        headers=admin_headers
    )

    assert assignment_response.status_code == 200

    rider_headers = auth_headers(partner_id, "rider")

    location_response = client.post(
        "/api/delivery-locations/",
        headers=rider_headers,
        json={
            "order_id": order_id,
            "partner_id": partner_id,
            "latitude": 12.9716,
            "longitude": 77.5946
        }
    )

    assert location_response.status_code == 200

    latest_response = client.get(
        f"/api/delivery-locations/{order_id}",
        headers=customer_headers
    )

    assert latest_response.status_code == 200
    assert latest_response.json()["location"]["latitude"] == 12.9716

    history_response = client.get(
        f"/api/delivery-locations/{order_id}/history",
        headers=customer_headers
    )

    assert history_response.status_code == 200
    assert history_response.json()["total_updates"] == 1

    tracking_response = client.get(
        f"/api/orders/{order_id}/tracking",
        headers=customer_headers
    )

    assert tracking_response.status_code == 200
    assert tracking_response.json()["tracking"]["delivery_partner"]["partner_id"] == partner_id


def test_live_order_tracking_sse():
    customer_headers = auth_headers(999, "customer")
    admin_headers = auth_headers(1, "admin")

    create_response = client.post(
        "/api/orders/",
        headers=customer_headers,
        json={
            "customer_id": 999,
            "restaurant_id": 999,
            "items": [
                {
                    "item_name": "SSE Tracking Test Meal",
                    "quantity": 1,
                    "unit_price": 25
                }
            ]
        }
    )

    assert create_response.status_code == 200

    order_id = create_response.json()["order"]["order_id"]

    payment_response = send_payment_success(order_id, 25)

    assert payment_response.status_code == 200

    for status in [
        "ACCEPTED",
        "READY",
        "PICKED_UP",
        "DELIVERED"
    ]:
        status_response = client.patch(
            f"/api/orders/{order_id}/status",
            headers=admin_headers,
            json={"status": status}
        )

        assert status_response.status_code == 200

    tracking_response = client.get(
        f"/api/orders/{order_id}/track",
        headers=customer_headers
    )

    assert tracking_response.status_code == 200
    assert "text/event-stream" in tracking_response.headers["content-type"]
    assert "event: order_update" in tracking_response.text
    assert order_id in tracking_response.text
    assert "DELIVERED" in tracking_response.text
    assert "eta_minutes" in tracking_response.text


def test_eta_calculation_with_rider_location():
    customer_headers = auth_headers(1201, "customer")
    admin_headers = auth_headers(1, "admin")

    create_response = client.post(
        "/api/orders/",
        headers=customer_headers,
        json={
            "customer_id": 1201,
            "restaurant_id": 1201,
            "delivery_latitude": 12.9816,
            "delivery_longitude": 77.6046,
            "items": [
                {
                    "item_name": "ETA Test Meal",
                    "quantity": 1,
                    "unit_price": 100
                }
            ]
        }
    )

    assert create_response.status_code == 200

    order_id = create_response.json()["order"]["order_id"]

    phone = generate_test_phone()

    partner_response = client.post(
        "/api/delivery-partners/",
        headers=admin_headers,
        json={
            "name": "ETA Test Rider",
            "phone": phone,
            "vehicle_number": "AP03ETA123"
        }
    )

    assert partner_response.status_code == 200

    partner_id = partner_response.json()["partner"]["partner_id"]

    assignment_response = client.patch(
        f"/api/delivery-partners/{order_id}/assign/{partner_id}",
        headers=admin_headers
    )

    assert assignment_response.status_code == 200

    rider_headers = auth_headers(partner_id, "rider")

    location_response = client.post(
        "/api/delivery-locations/",
        headers=rider_headers,
        json={
            "order_id": order_id,
            "partner_id": partner_id,
            "latitude": 12.9716,
            "longitude": 77.5946
        }
    )

    assert location_response.status_code == 200

    tracking_response = client.get(
        f"/api/orders/{order_id}/tracking",
        headers=customer_headers
    )

    assert tracking_response.status_code == 200

    tracking = tracking_response.json()["tracking"]

    assert tracking["remaining_distance_km"] > 0
    assert tracking["eta_minutes"] > 5
    assert tracking["eta_status"] == "AVAILABLE"


def test_eta_without_destination_coordinates():
    customer_headers = auth_headers(1202, "customer")

    create_response = client.post(
        "/api/orders/",
        headers=customer_headers,
        json={
            "customer_id": 1202,
            "restaurant_id": 1202,
            "items": [
                {
                    "item_name": "No Destination Test",
                    "quantity": 1,
                    "unit_price": 50
                }
            ]
        }
    )

    assert create_response.status_code == 200

    order_id = create_response.json()["order"]["order_id"]

    tracking_response = client.get(
        f"/api/orders/{order_id}/tracking",
        headers=customer_headers
    )

    assert tracking_response.status_code == 200

    tracking = tracking_response.json()["tracking"]

    assert tracking["eta_minutes"] is None
    assert tracking["eta_status"] == "MISSING_DESTINATION"


def test_eta_without_rider_location():
    customer_headers = auth_headers(1203, "customer")

    create_response = client.post(
        "/api/orders/",
        headers=customer_headers,
        json={
            "customer_id": 1203,
            "restaurant_id": 1203,
            "delivery_latitude": 12.9816,
            "delivery_longitude": 77.6046,
            "items": [
                {
                    "item_name": "No Rider Location Test",
                    "quantity": 1,
                    "unit_price": 75
                }
            ]
        }
    )

    assert create_response.status_code == 200

    order_id = create_response.json()["order"]["order_id"]

    tracking_response = client.get(
        f"/api/orders/{order_id}/tracking",
        headers=customer_headers
    )

    assert tracking_response.status_code == 200

    tracking = tracking_response.json()["tracking"]

    assert tracking["eta_minutes"] is None
    assert tracking["eta_status"] == "WAITING_FOR_RIDER_LOCATION"
