
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, Field


class OrderItem(BaseModel):
    item_name: str
    quantity: int = Field(gt=0)
    unit_price: Decimal = Field(default=Decimal("0.00"), ge=0)


class OrderCreate(BaseModel):
    customer_id: int
    restaurant_id: int
    items: List[OrderItem]

    delivery_latitude: Optional[float] = Field(
        default=None,
        ge=-90,
        le=90
    )

    delivery_longitude: Optional[float] = Field(
        default=None,
        ge=-180,
        le=180
    )
