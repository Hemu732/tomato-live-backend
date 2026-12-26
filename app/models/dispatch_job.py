
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, func

from app.database import Base


class DispatchJob(Base):
    __tablename__ = "dispatch_jobs"

    id = Column(Integer, primary_key=True, index=True)

    order_id = Column(
        String,
        ForeignKey("orders.order_id"),
        unique=True,
        nullable=False
    )

    status = Column(
        String,
        nullable=False,
        default="PENDING"
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )
