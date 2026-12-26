
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.database import get_db
from app.auth.security import get_current_user
from app.auth.permissions import verify_rider_identity
from app.schemas.delivery_partner import DeliveryPartnerCreate
from app.services.delivery_partner_service import (
    register_delivery_partner_service,
    get_all_delivery_partners_service,
    assign_delivery_partner_service,
    update_delivery_partner_availability_service
)


router = APIRouter(
    prefix="/api/delivery-partners",
    tags=["Delivery Partners"]
)


class DeliveryPartnerAvailabilityUpdate(BaseModel):
    is_available: bool


@router.post("/")
def register_delivery_partner(
    partner: DeliveryPartnerCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    if current_user["role"] != "admin":
        raise HTTPException(
            status_code=403,
            detail="Admin access required"
        )

    try:
        result = register_delivery_partner_service(
            db,
            partner
        )

        return {
            "message": "Delivery partner registered successfully",
            "partner": result
        }

    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Unable to register delivery partner. Phone number may already exist."
        )


@router.get("/")
def get_all_delivery_partners(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    if current_user["role"] != "admin":
        raise HTTPException(
            status_code=403,
            detail="Admin access required"
        )

    result = get_all_delivery_partners_service(db)

    return {
        "message": "Delivery partners retrieved successfully",
        "total_partners": len(result),
        "delivery_partners": result
    }


@router.patch("/{order_id}/assign/{partner_id}")
def assign_delivery_partner(
    order_id: str,
    partner_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    if current_user["role"] != "admin":
        raise HTTPException(
            status_code=403,
            detail="Admin access required"
        )

    result = assign_delivery_partner_service(
        db,
        order_id,
        partner_id
    )

    if "error" in result:
        raise HTTPException(
            status_code=404,
            detail=result["error"]
        )

    return {
        "message": "Delivery partner assigned successfully",
        "assignment": result
    }


@router.patch("/{partner_id}/availability")
def update_delivery_partner_availability(
    partner_id: int,
    availability_data: DeliveryPartnerAvailabilityUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    verify_rider_identity(
        current_user,
        partner_id
    )

    result = update_delivery_partner_availability_service(
        db,
        partner_id,
        availability_data.is_available
    )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Delivery partner not found"
        )

    return {
        "message": "Delivery partner availability updated successfully",
        "partner": result
    }
