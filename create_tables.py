
from app.database import engine, Base
from app.models.order import Order, OrderItem
from app.models.delivery_partner import DeliveryPartner
from app.models.delivery_location import DeliveryLocation

print("Creating database tables...")

Base.metadata.create_all(bind=engine)

print("Database tables created successfully!")
