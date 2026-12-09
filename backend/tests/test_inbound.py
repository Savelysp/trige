from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Client, ClientChannel, Message, Ticket
from app.models.enums import Channel, TicketStatus
from app.services.inbound import handle_inbound


async def _count(session: AsyncSession, model: type) -> int:
    return await session.scalar(select(func.count()).select_from(model)) or 0


async def test_first_inbound_creates_client_ticket_and_message(
    session: AsyncSession,
) -> None:
    result = await handle_inbound(
        session,
        channel=Channel.TELEGRAM,
        external_id="12345",
        text="Не приходит заказ",
        display_name="Иван",
    )
    await session.commit()

    assert result.client_created is True
    assert result.ticket_created is True
    assert result.ticket.subject == "Не приходит заказ"
    assert await _count(session, Client) == 1
    assert await _count(session, ClientChannel) == 1
    assert await _count(session, Ticket) == 1
    assert await _count(session, Message) == 1


async def test_second_inbound_reuses_ticket(session: AsyncSession) -> None:
    first = await handle_inbound(
        session,
        channel=Channel.TELEGRAM,
        external_id="12345",
        text="Не приходит заказ",
    )
    await session.commit()

    second = await handle_inbound(
        session,
        channel=Channel.TELEGRAM,
        external_id="12345",
        text="Ну что там?",
    )
    await session.commit()

    assert second.ticket.id == first.ticket.id
    assert second.ticket_created is False
    assert await _count(session, Client) == 1
    assert await _count(session, ClientChannel) == 1
    assert await _count(session, Ticket) == 1
    assert await _count(session, Message) == 2


async def test_new_address_creates_new_client_and_ticket(
    session: AsyncSession,
) -> None:
    await handle_inbound(
        session,
        channel=Channel.TELEGRAM,
        external_id="12345",
        text="Первый",
    )
    await session.commit()

    second = await handle_inbound(
        session,
        channel=Channel.EMAIL,
        external_id="ivan@example.com",
        text="Второй",
    )
    await session.commit()

    assert second.client_created is True
    assert second.ticket_created is True
    assert await _count(session, Client) == 2
    assert await _count(session, ClientChannel) == 2
    assert await _count(session, Ticket) == 2


async def test_resolved_ticket_creates_new_ticket(session: AsyncSession) -> None:
    first = await handle_inbound(
        session,
        channel=Channel.TELEGRAM,
        external_id="12345",
        text="Первый вопрос",
    )
    await session.commit()

    first.ticket.status = TicketStatus.RESOLVED
    await session.commit()

    second = await handle_inbound(
        session,
        channel=Channel.TELEGRAM,
        external_id="12345",
        text="Новый вопрос",
    )
    await session.commit()

    assert second.ticket.id != first.ticket.id
    assert second.ticket_created is True
    assert await _count(session, Ticket) == 2
    assert await _count(session, Message) == 2
