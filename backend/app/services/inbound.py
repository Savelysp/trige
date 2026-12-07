from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Client, ClientChannel, Message, Ticket
from app.models.enums import Channel, MessageAuthorType, TicketStatus


@dataclass(frozen=True, slots=True)
class InboundResult:
    ticket: Ticket
    message: Message
    client_created: bool
    ticket_created: bool


async def handle_inbound(
    session: AsyncSession,
    *,
    channel: Channel,
    external_id: str,
    text: str,
    display_name: str | None = None,
) -> InboundResult:
    client_channel = await session.scalar(
        select(ClientChannel).where(
            ClientChannel.channel == channel,
            ClientChannel.external_id == external_id,
        )
    )

    client_created = client_channel is None
    if client_channel is None:
        client = Client(display_name=display_name)
        session.add(client)
        await session.flush()

        client_channel = ClientChannel(
            client_id=client.id,
            channel=channel,
            external_id=external_id,
        )
        session.add(client_channel)
        await session.flush()

    ticket = await session.scalar(
        select(Ticket)
        .where(
            Ticket.client_channel_id == client_channel.id,
            Ticket.status.in_([TicketStatus.NEW, TicketStatus.OPEN, TicketStatus.PENDING]),
        )
        .order_by(Ticket.last_message_at.desc())
        .limit(1)
    )

    now = datetime.now(UTC)
    ticket_created = ticket is None
    if ticket is None:
        ticket = Ticket(
            client_channel_id=client_channel.id,
            subject=_subject_from(text),
            status=TicketStatus.NEW,
            last_message_at=now,
        )
        session.add(ticket)
        await session.flush()

    message = Message(
        ticket_id=ticket.id,
        author_type=MessageAuthorType.CLIENT,
        body_text=text,
    )
    session.add(message)
    ticket.last_message_at = now
    await session.flush()

    return InboundResult(
        ticket=ticket,
        message=message,
        client_created=client_created,
        ticket_created=ticket_created,
    )


def _subject_from(text: str) -> str:
    subject = " ".join(text.split())
    return subject[:500] or "Без темы"
