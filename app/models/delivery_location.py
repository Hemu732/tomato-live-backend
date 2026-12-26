
from sqlalchemy import Column, Integer, String, ForeignKey, Float, DateTime, func

from app.database import Base


class DeliveryLocation(Base):
    __tablename__ = "delivery_locations"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    order_id = Column(
        String,
        ForeignKey("orders.order_id"),
        nullable=False
    )

    partner_id = Column(
        Integer,
        ForeignKey("delivery_partners.partner_id"),
        nullable=False
    )

    latitude = Column(Float, nullable=False)

    longitude = Column(Float, nullable=False)

    recorded_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
