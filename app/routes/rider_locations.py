
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.auth.security import get_current_user
from app.auth.permissions import verify_rider_identity
from app.models.delivery_partner import DeliveryPartner
from app.schemas.rider_location import RiderLocationCreate
from app.services.rider_location_service import (
    update_rider_location,
    get_rider_location_status
)


router = APIRouter(
    prefix="/api/riders",
    tags=["Rider Tracking"]
)


@router.post("/{rider_id}/location")
def update_location(
    rider_id: int,
    request: RiderLocationCreate,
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

    location = update_rider_location(
        db,
        rider_id,
        request.latitude,
        request.longitude
    )

    return {
        "message": "Rider location updated successfully",
        "rider_id": rider_id,
        "latitude": location.latitude,
        "longitude": location.longitude,
        "is_online": True
    }


@router.get("/{rider_id}/location")
def get_location(
    rider_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    verify_rider_identity(current_user, rider_id)

    result = get_rider_location_status(db, rider_id)

    if not result:
        raise HTTPException(
            status_code=404,
            detail="Rider location not found"
        )

    return result
