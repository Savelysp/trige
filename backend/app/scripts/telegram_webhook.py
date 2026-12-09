import argparse
import asyncio

import httpx

from app.core.config import settings


def _token() -> str:
    if settings.telegram_bot_token is None:
        raise SystemExit("TELEGRAM_BOT_TOKEN is not set")
    value = settings.telegram_bot_token.get_secret_value()
    if not value:
        raise SystemExit("TELEGRAM_BOT_TOKEN is not set")
    return value


async def call(method: str, payload: dict | None = None) -> object:
    token = _token()
    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.post(
            f"https://api.telegram.org/bot{token}/{method}",
            json=payload or {},
        )

    data = response.json()
    if not data.get("ok"):
        raise SystemExit(f"Telegram API error: {data}")
    return data.get("result")


async def main_async(command: str, url: str | None) -> None:
    if command == "set":
        if not url:
            raise SystemExit("URL is required for set")
        payload: dict[str, object] = {
            "url": url,
            "allowed_updates": ["message"],
        }
        if settings.telegram_webhook_secret is not None:
            secret = settings.telegram_webhook_secret.get_secret_value()
            if secret:
                payload["secret_token"] = secret
        print(await call("setWebhook", payload))
    elif command == "info":
        print(await call("getWebhookInfo"))
    elif command == "delete":
        print(await call("deleteWebhook", {"drop_pending_updates": False}))


def main() -> None:
    parser = argparse.ArgumentParser(description="Manage the Telegram webhook")
    parser.add_argument("command", choices=["set", "info", "delete"])
    parser.add_argument("url", nargs="?")
    args = parser.parse_args()

    asyncio.run(main_async(args.command, args.url))


if __name__ == "__main__":
    main()
