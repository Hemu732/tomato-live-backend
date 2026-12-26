
from fastapi import FastAPI

from app.routes.orders import router as orders_router
from app.routes.delivery_partners import router as delivery_partners_router
from app.routes.delivery_locations import router as delivery_locations_router


app = FastAPI(
    title="Tomato Live API",
    description="Order Dispatch and Live Tracking Backend",
    version="1.0.0"
)


app.include_router(orders_router)
app.include_router(delivery_partners_router)
app.include_router(delivery_locations_router)


@app.get("/")
def home():
    return {
        "message": "Welcome to Tomato Live Backend!",
        "status": "Running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }
