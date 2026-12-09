from collections.abc import AsyncIterator

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.api.deps import get_current_user, get_session
from app.core.config import settings
from app.main import app
from app.models import User
from app.models.enums import Channel
from app.services.inbound import handle_inbound


def _override_dependencies(
    sessionmaker: async_sessionmaker[AsyncSession],
    operator: User,
) -> None:
    async def override_get_session() -> AsyncIterator[AsyncSession]:
        async with sessionmaker() as session:
            yield session

    async def override_get_current_user() -> User:
        return operator

    app.dependency_overrides[get_session] = override_get_session
    app.dependency_overrides[get_current_user] = override_get_current_user


async def test_operator_can_list_ticket_and_reply(
    session: AsyncSession,
    sessionmaker: async_sessionmaker[AsyncSession],
    operator: User,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "telegram_bot_token", None)

    inbound = await handle_inbound(
        session,
        channel=Channel.TELEGRAM,
        external_id="12345",
        text="Не приходит заказ",
        display_name="Иван",
    )
    await session.commit()

    _override_dependencies(sessionmaker, operator)

    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport,
            base_url="http://testserver",
        ) as client:
            response = await client.get("/api/v1/tickets")
            assert response.status_code == 200

            tickets = response.json()
            assert len(tickets) == 1
            assert tickets[0]["id"] == str(inbound.ticket.id)
            assert tickets[0]["subject"] == "Не приходит заказ"
            assert tickets[0]["client_channel"]["channel"] == "telegram"
            assert tickets[0]["client_channel"]["client"]["display_name"] == "Иван"

            detail = await client.get(f"/api/v1/tickets/{inbound.ticket.id}")
            assert detail.status_code == 200
            assert len(detail.json()["messages"]) == 1

            reply = await client.post(
                f"/api/v1/tickets/{inbound.ticket.id}/messages",
                json={"body_text": "Проверяю заказ"},
            )
            assert reply.status_code == 201
            assert reply.json()["author_type"] == "operator"
            assert reply.json()["author_user_id"] == str(operator.id)
            assert reply.json()["body_text"] == "Проверяю заказ"
            assert reply.json()["status"] == "sent"
            assert reply.json()["external_message_id"].startswith("mock-")

            detail = await client.get(f"/api/v1/tickets/{inbound.ticket.id}")
            assert detail.status_code == 200
            messages = detail.json()["messages"]
            assert len(messages) == 2
            assert messages[1]["author_type"] == "operator"
    finally:
        app.dependency_overrides.clear()


async def test_operator_can_update_status_and_filter_tickets(
    session: AsyncSession,
    sessionmaker: async_sessionmaker[AsyncSession],
    operator: User,
) -> None:
    inbound = await handle_inbound(
        session,
        channel=Channel.TELEGRAM,
        external_id="12345",
        text="Не приходит заказ",
    )
    await session.commit()

    _override_dependencies(sessionmaker, operator)

    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport,
            base_url="http://testserver",
        ) as client:
            response = await client.patch(
                f"/api/v1/tickets/{inbound.ticket.id}",
                json={"status": "resolved"},
            )
            assert response.status_code == 200
            assert response.json()["status"] == "resolved"

            resolved = await client.get("/api/v1/tickets?status=resolved")
            assert len(resolved.json()) == 1

            new = await client.get("/api/v1/tickets?status=new")
            assert new.json() == []

            telegram = await client.get("/api/v1/tickets?channel=telegram")
            assert len(telegram.json()) == 1

            email = await client.get("/api/v1/tickets?channel=email")
            assert email.json() == []
    finally:
        app.dependency_overrides.clear()
