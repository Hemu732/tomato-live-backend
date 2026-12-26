
import asyncio
import json

from pydantic import BaseModel
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Header, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.database import get_db, SessionLocal
from app.schemas.order import OrderCreate
from app.auth.security import get_current_user
from app.auth.permissions import (
    verify_order_access,
    verify_order_status_permission
)
from app.services.order_service import (
    create_order_service,
    get_all_orders_service,
    get_order_by_id_service,
    update_order_status_service,
    get_complete_order_tracking_service
)
from app.services.dispatch_queue_service import enqueue_dispatch_job


router = APIRouter(
    prefix="/api/orders",
    tags=["Orders"]
)


class OrderStatusUpdate(BaseModel):
    status: Literal[
        "PLACED",
        "ACCEPTED",
        "READY",
        "PICKED_UP",
        "DELIVERED",
        "CANCELLED"
    ]


@router.post("/")
@router.post("", include_in_schema=False)
def create_order(
    order: OrderCreate,
    idempotency_key: str = Header(
        default=None,
        alias="Idempotency-Key"
    ),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    if current_user["role"] not in ["customer", "admin"]:
        raise HTTPException(
            status_code=403,
            detail="Only customers can create orders"
        )

    if (
        current_user["role"] == "customer"
        and str(order.customer_id) != str(current_user["id"])
    ):
        raise HTTPException(
            status_code=403,
            detail="You cannot create an order for another customer"
        )

    result = create_order_service(
        db,
        order,
        idempotency_key
    )

    return {
        "message": "Order created or retrieved successfully",
        "order": result
    }


@router.get("/")
def get_all_orders(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    if current_user["role"] != "admin":
        raise HTTPException(
            status_code=403,
            detail="Admin access required"
        )

    result = get_all_orders_service(db)

    return {
        "message": "Orders retrieved successfully",
        "total_orders": len(result),
        "orders": result
    }


@router.get("/{order_id}")
def get_order_by_id(
    order_id: str,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    verify_order_access(db, order_id, current_user)

    result = get_order_by_id_service(db, order_id)

    return {
        "message": "Order retrieved successfully",
        "order": result
    }


@router.post("/{order_id}/status")
@router.patch("/{order_id}/status")
def update_order_status(
    order_id: str,
    status_data: OrderStatusUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    order = verify_order_access(db, order_id, current_user)

    verify_order_status_permission(
        order,
        current_user,
        status_data.status
    )

    result = update_order_status_service(
        db,
        order_id,
        status_data.status
    )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    if "error" in result:
        raise HTTPException(
            status_code=400,
            detail=result["error"]
        )

    if status_data.status == "READY":
        enqueue_dispatch_job(db, order_id)

    return {
        "message": "Order status updated successfully",
        "order": result
    }


@router.get("/{order_id}/tracking")
def get_complete_order_tracking(
    order_id: str,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    verify_order_access(db, order_id, current_user)

    result = get_complete_order_tracking_service(
        db,
        order_id
    )

    return {
        "message": "Complete order tracking details retrieved successfully",
        "tracking": result
    }


async def order_tracking_stream(order_id: str, request: Request):
    terminal_statuses = ["DELIVERED", "CANCELLED"]

    while True:
        if await request.is_disconnected():
            break

        db = SessionLocal()

        try:
            tracking = get_complete_order_tracking_service(
                db,
                order_id
            )
        finally:
            db.close()

        if tracking is None:
            yield (
                "event: error\n"
                'data: {"detail":"Order not found"}\n\n'
            )
            break

        event_data = {
            "order_id": tracking["order_id"],
            "status": tracking["status"],
            "payment_status": tracking["payment_status"],
            "delivery_partner": tracking["delivery_partner"],
            "latest_delivery_location": tracking["latest_delivery_location"],
            "delivery_latitude": tracking["delivery_latitude"],
            "delivery_longitude": tracking["delivery_longitude"],
            "remaining_distance_km": tracking["remaining_distance_km"],
            "eta_minutes": tracking["eta_minutes"],
            "eta_status": tracking["eta_status"]
        }

        yield (
            "event: order_update\n"
            f"data: {json.dumps(event_data, default=str)}\n\n"
        )

        if tracking["status"] in terminal_statuses:
            break

        await asyncio.sleep(3)


@router.get("/{order_id}/track")
def track_order_live(
    order_id: str,
    request: Request,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    verify_order_access(db, order_id, current_user)

    return StreamingResponse(
        order_tracking_stream(order_id, request),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )
