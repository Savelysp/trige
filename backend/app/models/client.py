import uuid
from typing import TYPE_CHECKING

from sqlalchemy import String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.models.channel import ClientChannel


class Client(TimestampMixin, Base):
    __tablename__ = "clients"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4,
    )
    display_name: Mapped[str | None] = mapped_column(String(200))

    channels: Mapped[list["ClientChannel"]] = relationship(
        back_populates="client",
        lazy="raise",
        passive_deletes=True,
    )
