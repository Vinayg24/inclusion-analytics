"""Role model — defines named roles with a JSON permissions blob."""
from __future__ import annotations

import uuid

from sqlalchemy import String, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Role(Base):
    __tablename__ = "roles"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, default=uuid.uuid4, index=True
    )
    name: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    # e.g. {"can_upload": true, "can_view_analytics": true, "can_manage_users": false}
    permissions: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)

    # Relationships
    users: Mapped[list["User"]] = relationship("User", back_populates="role_obj", lazy="raise")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Role name={self.name!r}>"

