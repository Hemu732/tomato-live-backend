
from app.models.delivery_partner import DeliveryPartner
from app.models.order import Order


def register_delivery_partner_service(db, partner):
    db_partner = DeliveryPartner(
        name=partner.name,
        phone=partner.phone,
        vehicle_number=partner.vehicle_number,
        is_available=True
    )

    try:
        db.add(db_partner)
        db.commit()
        db.refresh(db_partner)
    except Exception:
        db.rollback()
        raise

    return {
        "partner_id": db_partner.partner_id,
        "name": db_partner.name,
        "phone": db_partner.phone,
        "vehicle_number": db_partner.vehicle_number,
        "is_available": db_partner.is_available
    }


def get_all_delivery_partners_service(db):
    partners = db.query(DeliveryPartner).all()

    return [
        {
            "partner_id": partner.partner_id,
            "name": partner.name,
            "phone": partner.phone,
            "vehicle_number": partner.vehicle_number,
            "is_available": partner.is_available
        }
        for partner in partners
    ]


def assign_delivery_partner_service(db, order_id, partner_id):
    order = db.query(Order).filter(
        Order.order_id == order_id
    ).first()

    if not order:
        return {"error": "Order not found"}

    partner = db.query(DeliveryPartner).filter(
        DeliveryPartner.partner_id == partner_id
    ).first()

    if not partner:
        return {"error": "Delivery partner not found"}

    if not partner.is_available:
        return {"error": "Delivery partner is not available"}

    try:
        order.delivery_partner_id = partner.partner_id
        partner.is_available = False

        db.commit()
        db.refresh(order)
        db.refresh(partner)
    except Exception:
        db.rollback()
        raise

    return {
        "order_id": order.order_id,
        "delivery_partner": {
            "partner_id": partner.partner_id,
            "name": partner.name,
            "phone": partner.phone,
            "vehicle_number": partner.vehicle_number
        },
        "status": order.status
    }

def update_delivery_partner_availability_service(db, partner_id, is_available):
    partner = db.query(DeliveryPartner).filter(
        DeliveryPartner.partner_id == partner_id
    ).first()

    if not partner:
        return None

    try:
        partner.is_available = is_available
        db.commit()
        db.refresh(partner)
    except Exception:
        db.rollback()
        raise

    return {
        "partner_id": partner.partner_id,
        "name": partner.name,
        "phone": partner.phone,
        "vehicle_number": partner.vehicle_number,
        "is_available": partner.is_available
    }
