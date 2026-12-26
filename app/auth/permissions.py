
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.order import Order


def verify_rider_identity(current_user, rider_id):
    if current_user["role"] != "rider":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Rider access required"
        )

    if str(current_user["id"]) != str(rider_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You cannot access another rider's resources"
        )


def verify_order_access(db: Session, order_id: str, current_user):
    order = db.query(Order).filter(
        Order.order_id == order_id
    ).first()

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found"
        )

    role = current_user["role"]
    user_id = str(current_user["id"])

    allowed = (
        role == "admin"
        or (
            role == "customer"
            and str(order.customer_id) == user_id
        )
        or (
            role == "restaurant"
            and str(order.restaurant_id) == user_id
        )
        or (
            role == "rider"
            and order.delivery_partner_id is not None
            and str(order.delivery_partner_id) == user_id
        )
    )

    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to access this order"
        )

    return order


def verify_order_status_permission(order, current_user, new_status):
    role = current_user["role"]
    user_id = str(current_user["id"])

    if role == "admin":
        return

    if role == "restaurant":
        if str(order.restaurant_id) != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot update another restaurant's order"
            )

        if new_status not in ["ACCEPTED", "READY", "CANCELLED"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Restaurants cannot perform this status transition"
            )

        return

    if role == "rider":
        if (
            order.delivery_partner_id is None
            or str(order.delivery_partner_id) != user_id
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This order is not assigned to you"
            )

        if new_status not in ["PICKED_UP", "DELIVERED"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Riders cannot perform this status transition"
            )

        return

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Insufficient permissions"
    )
