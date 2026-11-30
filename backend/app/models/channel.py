import uuid

from sqlalchemy import (
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.client import Client
from app.models.enums import Channel, channel_enum


class ClientChannel(Base):
    __tablename__ = "client_channels"
    __table_args__ = (
        UniqueConstraint(
            "channel",
            "external_id",
            name="uq_client_channels_channel_external_id",
        ),
        Index("ix_client_channels_client_id", "client_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4,
    )
    external_id: Mapped[str] = mapped_column(String(320))
    channel: Mapped[Channel] = mapped_column(channel_enum)
    client_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("clients.id", ondelete="CASCADE"),
    )

    client: Mapped[Client] = relationship(
        back_populates="channels", 
        lazy="raise"
    )
