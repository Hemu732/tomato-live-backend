
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.database import get_db
from app.schemas.order import OrderCreate
from app.services.order_service import (
    create_order_service,
    get_all_orders_service,
    get_order_by_id_service,
    update_order_status_service,
    get_complete_order_tracking_service
)


router = APIRouter(
    prefix="/api/orders",
    tags=["Orders"]
)


class OrderStatusUpdate(BaseModel):
    status: Literal[
        "PLACED",
        "ACCEPTED",
        "PREPARING",
        "OUT_FOR_DELIVERY",
        "DELIVERED",
        "CANCELLED"
    ]


@router.post("/")
def create_order(
    order: OrderCreate,
    db: Session = Depends(get_db)
):
    result = create_order_service(db, order)

    return {
        "message": "Order created successfully",
        "order": result
    }


@router.get("/")
def get_all_orders(
    db: Session = Depends(get_db)
):
    result = get_all_orders_service(db)

    return {
        "message": "Orders retrieved successfully",
        "total_orders": len(result),
        "orders": result
    }


@router.get("/{order_id}")
def get_order_by_id(
    order_id: str,
    db: Session = Depends(get_db)
):
    result = get_order_by_id_service(db, order_id)

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    return {
        "message": "Order retrieved successfully",
        "order": result
    }


@router.patch("/{order_id}/status")
def update_order_status(
    order_id: str,
    status_data: OrderStatusUpdate,
    db: Session = Depends(get_db)
):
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

    return {
        "message": "Order status updated successfully",
        "order": result
    }


@router.get("/{order_id}/tracking")
def get_complete_order_tracking(
    order_id: str,
    db: Session = Depends(get_db)
):
    result = get_complete_order_tracking_service(
        db,
        order_id
    )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    return {
        "message": "Complete order tracking details retrieved successfully",
        "tracking": result
    }




