
from pydantic import BaseModel, Field


class DeliveryLocationCreate(BaseModel):
    order_id: str
    partner_id: int
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
