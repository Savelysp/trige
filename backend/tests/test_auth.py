from collections.abc import AsyncIterator

import httpx
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.api.deps import get_session
from app.main import app
from app.models import User


async def test_login_returns_token_and_protects_tickets(
    sessionmaker: async_sessionmaker[AsyncSession],
    operator: User,
) -> None:
    async def override_get_session() -> AsyncIterator[AsyncSession]:
        async with sessionmaker() as session:
            yield session

    app.dependency_overrides[get_session] = override_get_session

    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport,
            base_url="http://testserver",
        ) as client:
            unauthorized = await client.get("/api/v1/tickets")
            assert unauthorized.status_code == 401

            bad_login = await client.post(
                "/api/v1/auth/login",
                json={"email": operator.email, "password": "wrong"},
            )
            assert bad_login.status_code == 401

            login = await client.post(
                "/api/v1/auth/login",
                json={"email": operator.email, "password": "secret"},
            )
            assert login.status_code == 200

            token = login.json()["access_token"]
            headers = {"Authorization": f"Bearer {token}"}

            me = await client.get("/api/v1/auth/me", headers=headers)
            assert me.status_code == 200
            assert me.json()["email"] == operator.email

            tickets = await client.get("/api/v1/tickets", headers=headers)
            assert tickets.status_code == 200
    finally:
        app.dependency_overrides.clear()
