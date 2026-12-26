
from pydantic import BaseModel, Field
from typing import List


class OrderItem(BaseModel):
    item_name: str
    quantity: int = Field(gt=0)


class OrderCreate(BaseModel):
    customer_id: int
    restaurant_id: int
    items: List[OrderItem]
