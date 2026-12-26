
import asyncio

from contextlib import asynccontextmanager
from fastapi import FastAPI

from app.routes.orders import router as orders_router
from app.routes.delivery_partners import router as delivery_partners_router
from app.routes.delivery_locations import router as delivery_locations_router
from app.routes.eval import router as eval_router
from app.routes.rider_locations import router as rider_locations_router
from app.routes.rider_offers import router as rider_offers_router
from app.routes.restaurant_locations import router as restaurant_locations_router

from app.services.dispatch_worker import run_dispatch_worker
from app.routes.payments import router as payments_router
from app.routes.support import router as support_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    worker_task = asyncio.create_task(run_dispatch_worker())

    yield

    worker_task.cancel()

    try:
        await worker_task
    except asyncio.CancelledError:
        pass


app = FastAPI(
    title="Tomato Live API",
    description="Order Dispatch and Live Tracking Backend",
    version="1.0.0",
    lifespan=lifespan
)


app.include_router(orders_router)
app.include_router(delivery_partners_router)
app.include_router(delivery_locations_router)
app.include_router(eval_router)
app.include_router(rider_locations_router)
app.include_router(rider_offers_router)
app.include_router(restaurant_locations_router)
app.include_router(payments_router)
app.include_router(support_router)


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
