from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.rider_location import RiderLocation


def update_rider_location(db: Session, rider_id: int, latitude: float, longitude: float):
    location = db.query(RiderLocation).filter(
        RiderLocation.rider_id == rider_id
    ).first()

    current_time = datetime.now(timezone.utc)

    if location:
        location.latitude = latitude
        location.longitude = longitude
        location.last_seen = current_time
    else:
        location = RiderLocation(
            rider_id=rider_id,
            latitude=latitude,
            longitude=longitude,
            last_seen=current_time
        )
        db.add(location)

    db.commit()
    db.refresh(location)

    return location


def get_rider_location_status(db: Session, rider_id: int):
    location = db.query(RiderLocation).filter(
        RiderLocation.rider_id == rider_id
    ).first()

    if not location:
        return None

    last_seen = location.last_seen

    if last_seen.tzinfo is None:
        last_seen = last_seen.replace(tzinfo=timezone.utc)

    is_online = datetime.now(timezone.utc) - last_seen <= timedelta(seconds=60)

    return {
        "rider_id": rider_id,
        "latitude": location.latitude,
        "longitude": location.longitude,
        "is_online": is_online
    }