
from app.models.order import Order, OrderItem
from app.models.delivery_partner import DeliveryPartner
from app.models.delivery_location import DeliveryLocation


def create_order_service(db, order):
    db_order = Order(
        customer_id=order.customer_id,
        restaurant_id=order.restaurant_id,
        status="PLACED",
        items=[
            OrderItem(
                item_name=item.item_name,
                quantity=item.quantity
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

    total_items = sum(
        item.quantity for item in db_order.items
    )

    return {
        "order_id": db_order.order_id,
        "customer_id": db_order.customer_id,
        "restaurant_id": db_order.restaurant_id,
        "items": [
            {
                "item_name": item.item_name,
                "quantity": item.quantity
            }
            for item in db_order.items
        ],
        "total_items": total_items,
        "status": db_order.status
    }


def get_all_orders_service(db):
    orders = db.query(Order).all()

    result = []

    for order in orders:
        result.append({
            "order_id": order.order_id,
            "customer_id": order.customer_id,
            "restaurant_id": order.restaurant_id,
            "status": order.status,
            "items": [
                {
                    "item_name": item.item_name,
                    "quantity": item.quantity
                }
                for item in order.items
            ],
            "total_items": sum(
                item.quantity for item in order.items
            )
        })

    return result


def get_order_by_id_service(db, order_id):
    order = db.query(Order).filter(
        Order.order_id == order_id
    ).first()

    if not order:
        return None

    return {
        "order_id": order.order_id,
        "customer_id": order.customer_id,
        "restaurant_id": order.restaurant_id,
        "status": order.status,
        "items": [
            {
                "item_name": item.item_name,
                "quantity": item.quantity
            }
            for item in order.items
        ],
        "total_items": sum(
            item.quantity for item in order.items
        )
    }


def update_order_status_service(db, order_id, new_status):
    order = db.query(Order).filter(
        Order.order_id == order_id
    ).first()

    if not order:
        return None

    allowed_transitions = {
        "PLACED": ["ACCEPTED", "CANCELLED"],
        "ACCEPTED": ["PREPARING", "CANCELLED"],
        "PREPARING": ["OUT_FOR_DELIVERY", "CANCELLED"],
        "OUT_FOR_DELIVERY": ["DELIVERED"],
        "DELIVERED": [],
        "CANCELLED": []
    }

    current_status = order.status

    if new_status not in allowed_transitions.get(current_status, []):
        return {
            "error": f"Invalid status transition from {current_status} to {new_status}"
        }

    try:
        order.status = new_status
        db.commit()
        db.refresh(order)
    except Exception:
        db.rollback()
        raise

    return {
        "order_id": order.order_id,
        "customer_id": order.customer_id,
        "restaurant_id": order.restaurant_id,
        "status": order.status
    }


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

    return {
        "order_id": order.order_id,
        "customer_id": order.customer_id,
        "restaurant_id": order.restaurant_id,
        "status": order.status,
        "items": [
            {
                "item_name": item.item_name,
                "quantity": item.quantity
            }
            for item in order.items
        ],
        "total_items": sum(
            item.quantity for item in order.items
        ),
        "delivery_partner": partner_details,
        "latest_delivery_location": latest_location
    }



