
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.order import Order
from app.auth.security import get_current_user


router = APIRouter(
    prefix="/api/support",
    tags=["AI Customer Support"]
)


class SupportRequest(BaseModel):
    question: str = Field(min_length=3, max_length=1000)
    order_id: str


@router.post("/ask")
def ask_support(
    request: SupportRequest,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    order = db.query(Order).filter(
        Order.order_id == request.order_id
    ).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    user_id = current_user.get("sub")
    role = current_user.get("role")

    if role == "customer" and str(order.customer_id) != str(user_id):
        raise HTTPException(
            status_code=403,
            detail="You cannot access this order"
        )

    question = request.question.lower()

    if any(word in question for word in ["late", "delay", "delayed"]):
        if order.status == "DELIVERED":
            answer = "Your order has already been delivered."
            reason = "Order delivered"
        elif order.status == "READY":
            answer = "Your order is ready and waiting for rider pickup."
            reason = "Awaiting rider pickup"
        elif order.status == "PICKED_UP":
            answer = "Your order has been picked up and is on the way."
            reason = "Delivery in progress"
        elif order.status == "PLACED":
            answer = "Your order is placed. Restaurant processing is pending."
            reason = "Restaurant processing"
        else:
            answer = f"Your order is currently {order.status}."
            reason = "Current order status"

    else:
        answer = f"Your order status is {order.status}."
        reason = "Order status inquiry"

    return {
        "order_id": order.order_id,
        "status": order.status,
        "total": float(order.total),
        "answer": answer,
        "delay_reason": reason,
        "source": "database"
    }
