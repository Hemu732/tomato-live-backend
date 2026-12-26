
import uuid

from sqlalchemy import Column, String, Integer, ForeignKey, Numeric, Float
from sqlalchemy.orm import relationship

from app.database import Base


class Order(Base):
    __tablename__ = "orders"

    order_id = Column(
        String,
        primary_key=True,
        default=lambda: str(uuid.uuid4())
    )

    customer_id = Column(Integer, nullable=False)
    restaurant_id = Column(Integer, nullable=False)

    delivery_partner_id = Column(
        Integer,
        ForeignKey("delivery_partners.partner_id"),
        nullable=True
    )

    delivery_latitude = Column(Float, nullable=True)
    delivery_longitude = Column(Float, nullable=True)

    status = Column(String, default="PLACED", nullable=False)

    total = Column(Numeric(10, 2), nullable=False, default=0)

    idempotency_key = Column(String, unique=True, nullable=True)

    payment_status = Column(
        String,
        nullable=False,
        default="PENDING"
    )

    items = relationship(
        "OrderItem",
        back_populates="order",
        cascade="all, delete-orphan"
    )


class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True, index=True)

    order_id = Column(
        String,
        ForeignKey("orders.order_id"),
        nullable=False
    )

    item_name = Column(String, nullable=False)
    quantity = Column(Integer, nullable=False)

    unit_price = Column(
        Numeric(10, 2),
        nullable=False,
        default=0
    )

    order = relationship(
        "Order",
        back_populates="items"
    )
