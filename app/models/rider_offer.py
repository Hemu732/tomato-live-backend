
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, func

from app.database import Base


class RiderOffer(Base):
    __tablename__ = "rider_offers"

    id = Column(Integer, primary_key=True, index=True)

    offer_id = Column(
        String,
        unique=True,
        nullable=False
    )

    order_id = Column(
        String,
        ForeignKey("orders.order_id"),
        nullable=False
    )

    rider_id = Column(
        Integer,
        ForeignKey("delivery_partners.partner_id"),
        nullable=False
    )

    status = Column(
        String,
        nullable=False,
        default="PENDING"
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    expires_at = Column(
        DateTime(timezone=True),
        nullable=False
    )
