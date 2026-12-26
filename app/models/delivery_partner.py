
from sqlalchemy import Column, Integer, String, Boolean

from app.database import Base


class DeliveryPartner(Base):
    __tablename__ = "delivery_partners"

    partner_id = Column(
        Integer,
        primary_key=True,
        index=True,
        autoincrement=True
    )

    name = Column(String, nullable=False)

    phone = Column(
        String,
        unique=True,
        nullable=False
    )

    vehicle_number = Column(
        String,
        nullable=False
    )

    is_available = Column(
        Boolean,
        default=True,
        nullable=False
    )
