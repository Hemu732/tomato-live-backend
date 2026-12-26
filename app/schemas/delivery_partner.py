
from pydantic import BaseModel, Field


class DeliveryPartnerCreate(BaseModel):
    name: str = Field(min_length=2)
    phone: str = Field(min_length=10, max_length=15)
    vehicle_number: str = Field(min_length=4)


class DeliveryPartnerResponse(BaseModel):
    partner_id: int
    name: str
    phone: str
    vehicle_number: str
    is_available: bool
