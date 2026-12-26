
import os
import secrets
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.actor import Actor
from app.models.rider_location import RiderLocation
from app.models.delivery_partner import DeliveryPartner
from app.models.restaurant_location import RestaurantLocation
from app.auth.security import create_access_token


router = APIRouter(prefix="/api/eval", tags=["Assessment"])


class ActorLocation(BaseModel):
    lat: float
    lng: float


class ActorRequest(BaseModel):
    riders: int = Field(ge=0, le=1000)
    restaurants: int = Field(ge=0, le=1000)
    customers: int = Field(ge=0, le=1000)
    near: ActorLocation
    rider_capacity: int = Field(default=2, ge=1, le=100)


@router.post("/actors")
def create_test_actors(
    request: ActorRequest,
    db: Session = Depends(get_db)
):
    if os.getenv("EVAL_ACTORS_ENABLED", "false").lower() != "true":
        raise HTTPException(
            status_code=404,
            detail="Assessment endpoint is disabled"
        )

    riders = []
    restaurants = []
    customers = []

    try:
        for _ in range(request.riders):
            partner = DeliveryPartner(
                name="Test Rider",
                phone="9" + str(secrets.randbelow(1000000000)).zfill(9),
                vehicle_number="TEST-" + uuid.uuid4().hex[:8].upper(),
                is_available=True
            )

            db.add(partner)
            db.flush()

            actor = Actor(
                name="Test Rider",
                role="rider",
                token_subject=str(partner.partner_id),
                capacity=request.rider_capacity
            )

            db.add(actor)

            rider_location = RiderLocation(
                rider_id=partner.partner_id,
                latitude=request.near.lat,
                longitude=request.near.lng
            )

            db.add(rider_location)

            riders.append({
                "id": partner.partner_id,
                "token": create_access_token(
                    str(partner.partner_id),
                    "rider"
                ),
                "capacity": request.rider_capacity
            })

        for _ in range(request.restaurants):
            restaurant_actor = Actor(
                name="Test Restaurant",
                role="restaurant",
                token_subject="restaurant-" + uuid.uuid4().hex,
                capacity=1
            )

            db.add(restaurant_actor)
            db.flush()

            restaurant_location = RestaurantLocation(
                restaurant_id=restaurant_actor.id,
                latitude=request.near.lat,
                longitude=request.near.lng
            )

            db.add(restaurant_location)

            restaurants.append({
                "id": restaurant_actor.id,
                "token": create_access_token(
                    str(restaurant_actor.id),
                    "restaurant"
                )
            })

        for _ in range(request.customers):
            customer_actor = Actor(
                name="Test Customer",
                role="customer",
                token_subject="customer-" + uuid.uuid4().hex,
                capacity=1
            )

            db.add(customer_actor)
            db.flush()

            customers.append({
                "id": customer_actor.id,
                "token": create_access_token(
                    str(customer_actor.id),
                    "customer"
                )
            })

        db.commit()

        return {
            "riders": riders,
            "restaurants": restaurants,
            "customers": customers
        }

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to create assessment actors"
        )
