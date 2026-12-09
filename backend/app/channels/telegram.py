import uuid

import httpx

from app.core.config import settings


class TelegramError(Exception):
    pass


def _token() -> str | None:
    if settings.telegram_bot_token is None:
        return None
    value = settings.telegram_bot_token.get_secret_value()
    return value or None


async def send_message(chat_id: str, text: str) -> str:
    token = _token()
    if token is None:
        return f"mock-{uuid.uuid4()}"

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                url,
                json={"chat_id": chat_id, "text": text},
            )
    except httpx.HTTPError as exc:
        raise TelegramError(str(exc)) from exc

    if response.status_code != 200:
        raise TelegramError(response.text)

    payload = response.json()
    if not payload.get("ok"):
        raise TelegramError(str(payload))

    return str(payload["result"]["message_id"])
