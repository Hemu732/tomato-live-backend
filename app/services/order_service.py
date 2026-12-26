
import math
from decimal import Decimal

from app.models.order import Order, OrderItem
from app.models.delivery_partner import DeliveryPartner
from app.models.delivery_location import DeliveryLocation


AVERAGE_DELIVERY_SPEED_KMH = 25
ETA_BUFFER_MINUTES = 5


def calculate_distance_km(lat1, lon1, lat2, lon2):
    earth_radius_km = 6371

    lat1 = math.radians(float(lat1))
    lon1 = math.radians(float(lon1))
    lat2 = math.radians(float(lat2))
    lon2 = math.radians(float(lon2))

    latitude_difference = lat2 - lat1
    longitude_difference = lon2 - lon1

    a = (
        math.sin(latitude_difference / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(longitude_difference / 2) ** 2
    )

    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return earth_radius_km * c


def calculate_eta(order, latest_location):
    if (
        order.delivery_latitude is None
        or order.delivery_longitude is None
    ):
        return {
            "remaining_distance_km": None,
            "eta_minutes": None,
            "eta_status": "MISSING_DESTINATION"
        }

    if latest_location is None:
        return {
            "remaining_distance_km": None,
            "eta_minutes": None,
            "eta_status": "WAITING_FOR_RIDER_LOCATION"
        }

    distance = calculate_distance_km(
        latest_location["latitude"],
        latest_location["longitude"],
        order.delivery_latitude,
        order.delivery_longitude
    )

    travel_minutes = (
        distance / AVERAGE_DELIVERY_SPEED_KMH
    ) * 60

    eta_minutes = math.ceil(
        travel_minutes + ETA_BUFFER_MINUTES
    )

    return {
        "remaining_distance_km": round(distance, 2),
        "eta_minutes": eta_minutes,
        "eta_status": "AVAILABLE"
    }


def order_response(order):
    return {
        "id": order.order_id,
        "order_id": order.order_id,
        "customer_id": order.customer_id,
        "restaurant_id": order.restaurant_id,
        "status": order.status,
        "total": float(order.total),
        "payment_status": order.payment_status,
        "delivery_latitude": order.delivery_latitude,
        "delivery_longitude": order.delivery_longitude,
        "items": [
            {
                "item_name": item.item_name,
                "quantity": item.quantity,
                "unit_price": float(item.unit_price)
            }
            for item in order.items
        ],
        "total_items": sum(
            item.quantity for item in order.items
        )
    }


def create_order_service(db, order, idempotency_key=None):
    if idempotency_key:
        existing_order = db.query(Order).filter(
            Order.idempotency_key == idempotency_key
        ).first()

        if existing_order:
            return order_response(existing_order)

    total = sum(
        (
            Decimal(str(item.unit_price)) * item.quantity
            for item in order.items
        ),
        Decimal("0.00")
    )

    db_order = Order(
        customer_id=order.customer_id,
        restaurant_id=order.restaurant_id,
        status="PLACED",
        total=total,
        idempotency_key=idempotency_key,
        payment_status="PENDING",
        delivery_latitude=order.delivery_latitude,
        delivery_longitude=order.delivery_longitude,
        items=[
            OrderItem(
                item_name=item.item_name,
                quantity=item.quantity,
                unit_price=item.unit_price
            )
            for item in order.items
        ]
    )

    try:
        db.add(db_order)
        db.commit()
        db.refresh(db_order)
    except Exception:
        db.rollback()
        raise

    return order_response(db_order)


def get_all_orders_service(db):
    orders = db.query(Order).all()
    return [order_response(order) for order in orders]


def get_order_by_id_service(db, order_id):
    order = db.query(Order).filter(
        Order.order_id == order_id
    ).first()

    if not order:
        return None

    return order_response(order)


def update_order_status_service(db, order_id, new_status):
    order = db.query(Order).filter(
        Order.order_id == order_id
    ).with_for_update().first()

    if not order:
        return None

    allowed_transitions = {
        "PLACED": ["ACCEPTED", "CANCELLED"],
        "ACCEPTED": ["READY", "CANCELLED"],
        "READY": ["PICKED_UP", "CANCELLED"],
        "PICKED_UP": ["DELIVERED"],
        "DELIVERED": [],
        "CANCELLED": []
    }

    current_status = order.status

    if new_status not in allowed_transitions.get(current_status, []):
        return {
            "error": (
                f"Invalid status transition from "
                f"{current_status} to {new_status}"
            )
        }

    if new_status == "ACCEPTED" and order.payment_status != "SUCCEEDED":
        return {
            "error": "Payment must be successful before order acceptance"
        }

    try:
        order.status = new_status
        db.commit()
        db.refresh(order)
    except Exception:
        db.rollback()
        raise

    return order_response(order)


def get_complete_order_tracking_service(db, order_id):
    order = db.query(Order).filter(
        Order.order_id == order_id
    ).first()

    if not order:
        return None

    partner_details = None
    latest_location = None

    if order.delivery_partner_id:
        partner = db.query(DeliveryPartner).filter(
            DeliveryPartner.partner_id == order.delivery_partner_id
        ).first()

        if partner:
            partner_details = {
                "partner_id": partner.partner_id,
                "name": partner.name,
                "phone": partner.phone,
                "vehicle_number": partner.vehicle_number
            }

        location = db.query(DeliveryLocation).filter(
            DeliveryLocation.order_id == order_id
        ).order_by(
            DeliveryLocation.recorded_at.desc(),
            DeliveryLocation.id.desc()
        ).first()

        if location:
            latest_location = {
                "latitude": location.latitude,
                "longitude": location.longitude,
                "recorded_at": location.recorded_at
            }

    result = order_response(order)
    result["delivery_partner"] = partner_details
    result["latest_delivery_location"] = latest_location
    result.update(calculate_eta(order, latest_location))

    return result
