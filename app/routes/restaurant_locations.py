
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.auth.security import get_current_user
from app.models.actor import Actor
from app.models.restaurant_location import RestaurantLocation


router = APIRouter(
    prefix="/api/restaurants",
    tags=["Restaurant Locations"]
)


class RestaurantLocationRequest(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


@router.post("/{restaurant_id}/location")
def save_restaurant_location(
    restaurant_id: int,
    request: RestaurantLocationRequest,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    if current_user["role"] != "restaurant":
        raise HTTPException(
            status_code=403,
            detail="Restaurant access required"
        )

    if str(current_user["id"]) != str(restaurant_id):
        raise HTTPException(
            status_code=403,
            detail="You cannot update another restaurant's location"
        )

    restaurant = db.query(Actor).filter(
        Actor.id == restaurant_id,
        Actor.role == "restaurant"
    ).first()

    if not restaurant:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found"
        )

    location = db.query(RestaurantLocation).filter(
        RestaurantLocation.restaurant_id == restaurant_id
    ).first()

    if location:
        location.latitude = request.latitude
        location.longitude = request.longitude
    else:
        location = RestaurantLocation(
            restaurant_id=restaurant_id,
            latitude=request.latitude,
            longitude=request.longitude
        )
        db.add(location)

    db.commit()
    db.refresh(location)

    return {
        "message": "Restaurant location saved successfully",
        "restaurant_id": restaurant_id,
        "latitude": location.latitude,
        "longitude": location.longitude
    }
