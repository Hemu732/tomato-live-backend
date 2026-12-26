from sqlalchemy import Column, Integer, ForeignKey, Float, DateTime, func, Index

from app.database import Base


class RiderLocation(Base):
    __tablename__ = "rider_locations"

    id = Column(Integer, primary_key=True, index=True)

    rider_id = Column(
        Integer,
        ForeignKey("delivery_partners.partner_id"),
        unique=True,
        nullable=False
    )

    latitude = Column(Float, nullable=False)

    longitude = Column(Float, nullable=False)

    last_seen = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )


Index("ix_rider_locations_coordinates", RiderLocation.latitude, RiderLocation.longitude)