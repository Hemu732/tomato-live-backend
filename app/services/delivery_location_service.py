
from app.models.delivery_location import DeliveryLocation
from app.models.order import Order
from app.models.delivery_partner import DeliveryPartner


def update_delivery_location_service(db, location):
    order = db.query(Order).filter(
        Order.order_id == location.order_id
    ).first()

    if not order:
        return {"error": "Order not found"}

    if order.delivery_partner_id != location.partner_id:
        return {"error": "Delivery partner is not assigned to this order"}

    partner = db.query(DeliveryPartner).filter(
        DeliveryPartner.partner_id == location.partner_id
    ).first()

    if not partner:
        return {"error": "Delivery partner not found"}

    db_location = DeliveryLocation(
        order_id=location.order_id,
        partner_id=location.partner_id,
        latitude=location.latitude,
        longitude=location.longitude
    )

    try:
        db.add(db_location)
        db.commit()
        db.refresh(db_location)
    except Exception:
        db.rollback()
        raise

    return {
        "message": "Delivery location updated successfully",
        "order_id": db_location.order_id,
        "partner_id": db_location.partner_id,
        "latitude": db_location.latitude,
        "longitude": db_location.longitude,
        "recorded_at": db_location.recorded_at
    }


def get_latest_delivery_location_service(db, order_id):
    location = db.query(DeliveryLocation).filter(
        DeliveryLocation.order_id == order_id
    ).order_by(
        DeliveryLocation.recorded_at.desc(),
        DeliveryLocation.id.desc()
    ).first()

    if not location:
        return None

    return {
        "order_id": location.order_id,
        "partner_id": location.partner_id,
        "latitude": location.latitude,
        "longitude": location.longitude,
        "recorded_at": location.recorded_at
    }

def get_delivery_location_history_service(db, order_id):
    order = db.query(Order).filter(
        Order.order_id == order_id
    ).first()

    if not order:
        return None

    locations = db.query(DeliveryLocation).filter(
        DeliveryLocation.order_id == order_id
    ).order_by(
        DeliveryLocation.recorded_at.asc(),
        DeliveryLocation.id.asc()
    ).all()

    return [
        {
            "order_id": location.order_id,
            "partner_id": location.partner_id,
            "latitude": location.latitude,
            "longitude": location.longitude,
            "recorded_at": location.recorded_at
        }
        for location in locations
    ]
