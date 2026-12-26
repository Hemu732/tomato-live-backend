
import uuid

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def generate_test_phone():
    return "9" + str(uuid.uuid4().int)[-9:]


def test_home():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "Running"


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_get_all_orders():
    response = client.get("/api/orders/")
    assert response.status_code == 200
    assert "orders" in response.json()


def test_get_all_delivery_partners():
    response = client.get("/api/delivery-partners/")
    assert response.status_code == 200
    assert "delivery_partners" in response.json()


def test_create_order():
    response = client.post(
        "/api/orders/",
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

    assert data["customer_id"] == 888
    assert data["restaurant_id"] == 888
    assert data["status"] == "PLACED"
    assert data["total_items"] == 2


def test_order_status_workflow():
    create_response = client.post(
        "/api/orders/",
        json={
            "customer_id": 777,
            "restaurant_id": 777,
            "items": [
                {
                    "item_name": "Status Test Pizza",
                    "quantity": 1
                }
            ]
        }
    )

    assert create_response.status_code == 200

    order_id = create_response.json()["order"]["order_id"]

    valid_response = client.patch(
        f"/api/orders/{order_id}/status",
        json={"status": "ACCEPTED"}
    )

    assert valid_response.status_code == 200
    assert valid_response.json()["order"]["status"] == "ACCEPTED"

    invalid_response = client.patch(
        f"/api/orders/{order_id}/status",
        json={"status": "DELIVERED"}
    )

    assert invalid_response.status_code == 400


def test_get_missing_order():
    response = client.get(
        "/api/orders/invalid-test-order-id"
    )

    assert response.status_code == 404


def test_invalid_order_quantity():
    response = client.post(
        "/api/orders/",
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

    first_response = client.post(
        "/api/delivery-partners/",
        json={
            "name": "Partner One",
            "phone": phone,
            "vehicle_number": "AP03TEST456"
        }
    )

    assert first_response.status_code == 200

    second_response = client.post(
        "/api/delivery-partners/",
        json={
            "name": "Partner Two",
            "phone": phone,
            "vehicle_number": "AP03TEST789"
        }
    )

    assert second_response.status_code == 400


def test_delivery_partner_assignment_and_gps_tracking():
    order_response = client.post(
        "/api/orders/",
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
        json={
            "name": "Tracking Test Partner",
            "phone": phone,
            "vehicle_number": "AP03GPS123"
        }
    )

    assert partner_response.status_code == 200

    partner_id = partner_response.json()["partner"]["partner_id"]

    assignment_response = client.patch(
        f"/api/delivery-partners/{order_id}/assign/{partner_id}"
    )

    assert assignment_response.status_code == 200

    location_response = client.post(
        "/api/delivery-locations/",
        json={
            "order_id": order_id,
            "partner_id": partner_id,
            "latitude": 12.9716,
            "longitude": 77.5946
        }
    )

    assert location_response.status_code == 200

    latest_response = client.get(
        f"/api/delivery-locations/{order_id}"
    )

    assert latest_response.status_code == 200
    assert latest_response.json()["location"]["latitude"] == 12.9716

    history_response = client.get(
        f"/api/delivery-locations/{order_id}/history"
    )

    assert history_response.status_code == 200
    assert history_response.json()["total_updates"] == 1

    tracking_response = client.get(
        f"/api/orders/{order_id}/tracking"
    )

    assert tracking_response.status_code == 200
    assert tracking_response.json()["tracking"]["delivery_partner"]["partner_id"] == partner_id

