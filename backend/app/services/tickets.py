import uuid
from collections.abc import Sequence
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import ClientChannel, Message, Ticket
from app.models.enums import MessageAuthorType


async def list_tickets(session: AsyncSession) -> Sequence[Ticket]:
    statement = (
        select(Ticket)
        .options(selectinload(Ticket.client_channel).selectinload(ClientChannel.client))
        .order_by(Ticket.last_message_at.desc())
    )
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
    ticket = await session.get(Ticket, ticket_id)
    if ticket is None:
        return None

    message = Message(
        ticket_id=ticket.id,
        author_type=MessageAuthorType.OPERATOR,
        author_user_id=author_user_id,
        body_text=body_text,
    )
    session.add(message)
    ticket.last_message_at = datetime.now(UTC)
    await session.flush()

    return message
