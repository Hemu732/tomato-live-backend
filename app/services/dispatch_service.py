
import math
import uuid

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.order import Order
from app.models.delivery_partner import DeliveryPartner
from app.models.rider_location import RiderLocation
from app.models.rider_offer import RiderOffer
from app.models.actor import Actor
from app.models.restaurant_location import RestaurantLocation


DISPATCH_RADIUS_KM = 5
RIDER_LOCATION_MAX_AGE_SECONDS = 60
OFFER_EXPIRY_SECONDS = 30


def calculate_distance(lat1, lon1, lat2, lon2):
    earth_radius = 6371

    lat1 = math.radians(lat1)
    lon1 = math.radians(lon1)
    lat2 = math.radians(lat2)
    lon2 = math.radians(lon2)

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    value = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    value = max(0, min(1, value))

    return earth_radius * 2 * math.atan2(
        math.sqrt(value),
        math.sqrt(1 - value)
    )


def dispatch_order(db: Session, order_id: str):
    order = db.query(Order).filter(
        Order.order_id == order_id
    ).with_for_update().first()

    if not order or order.status != "READY":
        return None

    if order.delivery_partner_id:
        return None

    restaurant = db.query(RestaurantLocation).filter(
        RestaurantLocation.restaurant_id == order.restaurant_id
    ).first()

    if not restaurant:
        return None

    now = datetime.now(timezone.utc)

    pending_offers = db.query(RiderOffer).filter(
        RiderOffer.order_id == order_id,
        RiderOffer.status == "PENDING"
    ).with_for_update().all()

    for offer in pending_offers:
        expires_at = offer.expires_at

        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)

        if expires_at > now:
            return None

        offer.status = "EXPIRED"

    db.flush()

    locations = db.query(
        RiderLocation,
        DeliveryPartner,
        Actor
    ).join(
        DeliveryPartner,
        RiderLocation.rider_id == DeliveryPartner.partner_id
    ).outerjoin(
        Actor,
        Actor.token_subject == DeliveryPartner.partner_id.cast(str)
    ).filter(
        DeliveryPartner.is_available.is_(True)
    ).all()

    candidates = []

    for location, rider, actor in locations:
        last_seen = location.last_seen

        if last_seen.tzinfo is None:
            last_seen = last_seen.replace(tzinfo=timezone.utc)

        if (now - last_seen).total_seconds() > RIDER_LOCATION_MAX_AGE_SECONDS:
            continue

        capacity = actor.capacity if actor else 1

        active_orders = db.query(Order).filter(
            Order.delivery_partner_id == rider.partner_id,
            Order.status.in_(["ACCEPTED", "READY", "PICKED_UP"])
        ).count()

        if active_orders >= capacity:
            continue

        previous_offer = db.query(RiderOffer).filter(
            RiderOffer.order_id == order_id,
            RiderOffer.rider_id == rider.partner_id
        ).first()

        if previous_offer:
            continue

        distance = calculate_distance(
            restaurant.latitude,
            restaurant.longitude,
            location.latitude,
            location.longitude
        )

        if distance <= DISPATCH_RADIUS_KM:
            candidates.append((distance, rider))

    candidates.sort(key=lambda item: item[0])

    if not candidates:
        db.commit()
        return None

    nearest_rider = candidates[0][1]

    offer = RiderOffer(
        offer_id=str(uuid.uuid4()),
        order_id=order_id,
        rider_id=nearest_rider.partner_id,
        status="PENDING",
        expires_at=now + timedelta(seconds=OFFER_EXPIRY_SECONDS)
    )

    try:
        db.add(offer)
        db.commit()
        db.refresh(offer)
    except Exception:
        db.rollback()
        raise

    return {
        "offer_id": offer.offer_id,
        "order_id": offer.order_id,
        "rider_id": offer.rider_id,
        "status": offer.status,
        "expires_at": offer.expires_at
    }
