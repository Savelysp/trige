import uuid
from collections.abc import Sequence
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.channels import telegram
from app.models import ClientChannel, Message, Ticket
from app.models.enums import Channel, MessageAuthorType, MessageStatus, TicketStatus


async def list_tickets(
    session: AsyncSession,
    *,
    status: TicketStatus | None = None,
    channel: Channel | None = None,
    limit: int = 50,
    offset: int = 0,
) -> Sequence[Ticket]:
    statement = (
        select(Ticket)
        .join(Ticket.client_channel)
        .options(selectinload(Ticket.client_channel).selectinload(ClientChannel.client))
        .order_by(Ticket.last_message_at.desc())
        .limit(limit)
        .offset(offset)
    )
    if status is not None:
        statement = statement.where(Ticket.status == status)
    if channel is not None:
        statement = statement.where(ClientChannel.channel == channel)

    return (await session.scalars(statement)).all()


async def get_ticket(session: AsyncSession, ticket_id: uuid.UUID) -> Ticket | None:
    statement = (
        select(Ticket)
        .options(
            selectinload(Ticket.client_channel).selectinload(ClientChannel.client),
            selectinload(Ticket.messages),
        )
        .where(Ticket.id == ticket_id)
    )
    return await session.scalar(statement)


async def add_operator_reply(
    session: AsyncSession,
    *,
    ticket_id: uuid.UUID,
    body_text: str,
    author_user_id: uuid.UUID | None = None,
) -> Message | None:
    statement = (
        select(Ticket).options(selectinload(Ticket.client_channel)).where(Ticket.id == ticket_id)
    )
    ticket = await session.scalar(statement)
    if ticket is None:
        return None

    message = Message(
        ticket_id=ticket.id,
        author_type=MessageAuthorType.OPERATOR,
        author_user_id=author_user_id,
        body_text=body_text,
        status=MessageStatus.QUEUED,
    )
    session.add(message)
    ticket.last_message_at = datetime.now(UTC)
    await session.flush()

    return message


async def deliver_message(session: AsyncSession, message: Message) -> Message:
    ticket = await session.get(Ticket, message.ticket_id)
    if ticket is None:
        message.status = MessageStatus.FAILED
        message.error = "Ticket not found"
        await session.flush()
        return message

    client_channel = await session.get(ClientChannel, ticket.client_channel_id)
    if client_channel is None:
        message.status = MessageStatus.FAILED
        message.error = "Client channel not found"
        await session.flush()
        return message

    if client_channel.channel == Channel.TELEGRAM:
        try:
            external_id = await telegram.send_message(
                client_channel.external_id,
                message.body_text,
            )
        except Exception as exc:
            message.status = MessageStatus.FAILED
            message.error = str(exc)
        else:
            message.status = MessageStatus.SENT
            message.external_message_id = external_id
            message.sent_at = datetime.now(UTC)
    else:
        message.status = MessageStatus.SENT
        message.external_message_id = f"mock-{uuid.uuid4()}"
        message.sent_at = datetime.now(UTC)

    await session.flush()
    return message


async def update_ticket_status(
    session: AsyncSession,
    *,
    ticket_id: uuid.UUID,
    status: TicketStatus,
) -> Ticket | None:
    statement = (
        select(Ticket)
        .options(selectinload(Ticket.client_channel).selectinload(ClientChannel.client))
        .where(Ticket.id == ticket_id)
    )
    ticket = await session.scalar(statement)
    if ticket is None:
        return None

    ticket.status = status
    await session.flush()

    return ticket
