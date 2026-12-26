
from sqlalchemy import Column, Integer, String, DateTime, Numeric, func

from app.database import Base


class PaymentEvent(Base):
    __tablename__ = "payment_events"

    id = Column(Integer, primary_key=True, index=True)

    event_id = Column(
        String,
        unique=True,
        nullable=False,
        index=True
    )

    order_id = Column(
        String,
        nullable=False,
        index=True
    )

    event_type = Column(
        String,
        nullable=False
    )

    amount = Column(
        Numeric(10, 2),
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
