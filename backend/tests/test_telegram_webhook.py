from collections.abc import AsyncIterator

import httpx
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.api.deps import get_session
from app.core.config import settings
from app.main import app
from app.models import Client, Message, Ticket


def _telegram_update(message_id: int) -> dict:
    return {
        "update_id": message_id,
        "message": {
            "message_id": message_id,
            "date": 1767225600,
            "chat": {"id": 12345, "type": "private"},
            "from": {"id": 12345, "first_name": "Иван"},
            "text": "Не приходит заказ",
        },
    }


async def test_telegram_webhook_creates_ticket_and_deduplicates(
    sessionmaker: async_sessionmaker[AsyncSession],
) -> None:
    async def override_get_session() -> AsyncIterator[AsyncSession]:
        async with sessionmaker() as session:
            yield session

    app.dependency_overrides[get_session] = override_get_session

    headers = {}
    secret = settings.telegram_webhook_secret
    if secret is not None and secret.get_secret_value():
        headers["X-Telegram-Bot-Api-Secret-Token"] = secret.get_secret_value()

    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport,
            base_url="http://testserver",
        ) as client:
            first = await client.post(
                "/webhooks/telegram",
                json=_telegram_update(1),
                headers=headers,
            )
            second = await client.post(
                "/webhooks/telegram",
                json=_telegram_update(1),
                headers=headers,
            )

        assert first.status_code == 200
        assert second.status_code == 200

        async with sessionmaker() as session:
            assert await session.scalar(select(func.count()).select_from(Client)) == 1
            assert await session.scalar(select(func.count()).select_from(Ticket)) == 1
            assert await session.scalar(select(func.count()).select_from(Message)) == 1
    finally:
        app.dependency_overrides.clear()
