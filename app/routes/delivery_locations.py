
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.auth.security import get_current_user
from app.auth.permissions import (
    verify_rider_identity,
    verify_order_access
)
from app.schemas.delivery_location import DeliveryLocationCreate
from app.services.delivery_location_service import (
    update_delivery_location_service,
    get_latest_delivery_location_service,
    get_delivery_location_history_service
)


router = APIRouter(
    prefix="/api/delivery-locations",
    tags=["Live Delivery Tracking"]
)


@router.post("/")
def update_delivery_location(
    location: DeliveryLocationCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    verify_rider_identity(
        current_user,
        location.partner_id
    )

    result = update_delivery_location_service(
        db,
        location
    )

    if "error" in result:
        if result["error"] == "Order not found":
            raise HTTPException(
                status_code=404,
                detail=result["error"]
            )

        raise HTTPException(
            status_code=403,
            detail=result["error"]
        )

    return result


@router.get("/{order_id}/history")
def get_delivery_location_history(
    order_id: str,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    verify_order_access(
        db,
        order_id,
        current_user
    )

    result = get_delivery_location_history_service(
        db,
        order_id
    )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    return {
        "message": "Delivery location history retrieved successfully",
        "total_updates": len(result),
        "locations": result
    }


@router.get("/{order_id}")
def get_latest_delivery_location(
    order_id: str,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    verify_order_access(
        db,
        order_id,
        current_user
    )

    result = get_latest_delivery_location_service(
        db,
        order_id
    )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="No delivery location found for this order"
        )

    return {
        "message": "Latest delivery location retrieved successfully",
        "location": result
    }
