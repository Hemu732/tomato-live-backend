
from sqlalchemy import text

from app.database import engine, Base
from app.models.order import Order, OrderItem
from app.models.delivery_partner import DeliveryPartner
from app.models.delivery_location import DeliveryLocation
from app.models.actor import Actor
from app.models.rider_location import RiderLocation
from app.models.rider_offer import RiderOffer
from app.models.dispatch_job import DispatchJob
from app.models.restaurant_location import RestaurantLocation
from app.models.payment_event import PaymentEvent


print("Creating and updating database tables...")

Base.metadata.create_all(bind=engine)

with engine.begin() as connection:
    connection.execute(text("""
        ALTER TABLE orders
        ADD COLUMN IF NOT EXISTS total NUMERIC(10, 2) NOT NULL DEFAULT 0
    """))

    connection.execute(text("""
        ALTER TABLE orders
        ADD COLUMN IF NOT EXISTS idempotency_key VARCHAR UNIQUE
    """))

    connection.execute(text("""
        ALTER TABLE orders
        ADD COLUMN IF NOT EXISTS payment_status VARCHAR NOT NULL DEFAULT 'PENDING'
    """))

    connection.execute(text("""
        ALTER TABLE orders
        ADD COLUMN IF NOT EXISTS delivery_latitude FLOAT
    """))

    connection.execute(text("""
        ALTER TABLE orders
        ADD COLUMN IF NOT EXISTS delivery_longitude FLOAT
    """))

    connection.execute(text("""
        ALTER TABLE order_items
        ADD COLUMN IF NOT EXISTS unit_price NUMERIC(10, 2) NOT NULL DEFAULT 0
    """))

print("Database tables updated successfully!")
