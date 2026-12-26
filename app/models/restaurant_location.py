
from sqlalchemy import Column, Integer, ForeignKey, Float, DateTime, func

from app.database import Base


class RestaurantLocation(Base):
    __tablename__ = "restaurant_locations"

    id = Column(Integer, primary_key=True, index=True)

    restaurant_id = Column(
        Integer,
        unique=True,
        nullable=False,
        index=True
    )

    latitude = Column(Float, nullable=False)

    longitude = Column(Float, nullable=False)

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )
