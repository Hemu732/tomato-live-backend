
from sqlalchemy import Column, Integer, String, DateTime, func

from app.database import Base


class Actor(Base):
    __tablename__ = "actors"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)

    name = Column(String, nullable=False)

    role = Column(String, nullable=False, index=True)

    token_subject = Column(String, unique=True, nullable=False)

    capacity = Column(Integer, nullable=False, default=1)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
