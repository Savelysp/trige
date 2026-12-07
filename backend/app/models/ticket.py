import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Index, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.mixins import TimestampMixin
from app.models.channel import ClientChannel
from app.models.enums import TicketStatus, ticket_status_enum

if TYPE_CHECKING:
    from app.models.message import Message


class Ticket(TimestampMixin, Base):
    __tablename__ = "tickets"
    __table_args__ = (
        Index("ix_tickets_status_last_message_at", "status", "last_message_at"),
        Index("ix_tickets_client_channel_id", "client_channel_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4,
    )
    client_channel_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("client_channels.id", ondelete="RESTRICT"),
    )
    subject: Mapped[str] = mapped_column(String(500))
    status: Mapped[TicketStatus] = mapped_column(
        ticket_status_enum,
        default=TicketStatus.NEW,
    )
    last_message_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    client_channel: Mapped[ClientChannel] = relationship(ClientChannel, lazy="raise")
    messages: Mapped[list["Message"]] = relationship(
        back_populates="ticket",
        lazy="raise",
        passive_deletes=True,
        order_by="Message.created_at",
    )
