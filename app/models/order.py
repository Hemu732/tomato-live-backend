
import uuid

from sqlalchemy import Column, String, Integer, ForeignKey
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

    status = Column(String, default="PLACED", nullable=False)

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

    order = relationship(
        "Order",
        back_populates="items"
    )
