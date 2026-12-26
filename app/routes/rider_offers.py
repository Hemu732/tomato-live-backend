
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.auth.security import get_current_user
from app.auth.permissions import verify_rider_identity
from app.models.rider_offer import RiderOffer
from app.models.delivery_partner import DeliveryPartner
from app.models.order import Order
from app.models.actor import Actor


router = APIRouter(
    prefix="/api/riders",
    tags=["Rider Offers"]
)


@router.get("/{rider_id}/offers")
def get_rider_offers(
    rider_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    verify_rider_identity(current_user, rider_id)

    rider = db.query(DeliveryPartner).filter(
        DeliveryPartner.partner_id == rider_id
    ).first()

    if not rider:
        raise HTTPException(
            status_code=404,
            detail="Rider not found"
        )

    now = datetime.now(timezone.utc)

    offers = db.query(RiderOffer).filter(
        RiderOffer.rider_id == rider_id,
        RiderOffer.status == "PENDING"
    ).all()

    result = []

    for offer in offers:
        expires_at = offer.expires_at

        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)

        if expires_at <= now:
            offer.status = "EXPIRED"
            continue

        result.append({
            "offer_id": offer.offer_id,
            "order_id": offer.order_id
        })

    db.commit()

    return {"offers": result}


@router.post("/{rider_id}/offers/{offer_id}/accept")
def accept_rider_offer(
    rider_id: int,
    offer_id: str,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    verify_rider_identity(current_user, rider_id)

    offer = db.query(RiderOffer).filter(
        RiderOffer.offer_id == offer_id,
        RiderOffer.rider_id == rider_id
    ).with_for_update().first()

    if not offer:
        raise HTTPException(
            status_code=404,
            detail="Offer not found"
        )

    now = datetime.now(timezone.utc)
    expires_at = offer.expires_at

    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if offer.status != "PENDING" or expires_at <= now:
        if offer.status == "PENDING":
            offer.status = "EXPIRED"
            db.commit()

        raise HTTPException(
            status_code=400,
            detail="Offer has expired or is no longer available"
        )

    order = db.query(Order).filter(
        Order.order_id == offer.order_id
    ).with_for_update().first()

    rider = db.query(DeliveryPartner).filter(
        DeliveryPartner.partner_id == rider_id
    ).with_for_update().first()

    if not order or not rider:
        raise HTTPException(
            status_code=404,
            detail="Order or rider not found"
        )

    if order.payment_status != "SUCCEEDED":
        raise HTTPException(
            status_code=409,
            detail="Payment must be successful before rider acceptance"
        )

    if order.status != "READY" or order.delivery_partner_id is not None:
        offer.status = "EXPIRED"
        db.commit()

        raise HTTPException(
            status_code=409,
            detail="Order is no longer available"
        )

    actor = db.query(Actor).filter(
        Actor.token_subject == str(rider_id),
        Actor.role == "rider"
    ).first()

    capacity = actor.capacity if actor else 1

    active_orders = db.query(Order).filter(
        Order.delivery_partner_id == rider_id,
        Order.status.in_(["ACCEPTED", "READY", "PICKED_UP"])
    ).count()

    if active_orders >= capacity:
        raise HTTPException(
            status_code=409,
            detail="Rider capacity exceeded"
        )

    order.delivery_partner_id = rider_id
    rider.is_available = active_orders + 1 < capacity
    offer.status = "ACCEPTED"

    db.query(RiderOffer).filter(
        RiderOffer.order_id == offer.order_id,
        RiderOffer.offer_id != offer.offer_id,
        RiderOffer.status == "PENDING"
    ).update(
        {"status": "EXPIRED"},
        synchronize_session=False
    )

    try:
        db.commit()
        db.refresh(order)
        db.refresh(rider)
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to accept rider offer"
        )

    return {
        "message": "Offer accepted successfully",
        "offer_id": offer.offer_id,
        "order_id": order.order_id,
        "rider_id": rider_id,
        "order_status": order.status,
        "active_orders": active_orders + 1,
        "capacity": capacity,
        "is_available": rider.is_available
    }
