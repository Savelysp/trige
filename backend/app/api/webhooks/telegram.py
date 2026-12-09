import secrets

from fastapi import APIRouter, HTTPException, Request, status

from app.api.deps import SessionDep
from app.core.config import settings
from app.models.enums import Channel
from app.services.inbound import handle_inbound

router = APIRouter(prefix="/telegram", tags=["webhooks"])


@router.post("")
async def telegram_webhook(request: Request, session: SessionDep) -> dict[str, bool]:
    secret = settings.telegram_webhook_secret
    if secret is not None and secret.get_secret_value():
        header = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
        if not secrets.compare_digest(header, secret.get_secret_value()):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid secret",
            )

    update = await request.json()
    message = update.get("message")
    if not isinstance(message, dict):
        return {"ok": True}

    text = message.get("text")
    if not isinstance(text, str):
        return {"ok": True}

    chat = message.get("chat")
    if not isinstance(chat, dict) or "id" not in chat:
        return {"ok": True}

    sender = message.get("from") or {}
    name_parts = [sender.get("first_name"), sender.get("last_name")]
    display_name = " ".join(part for part in name_parts if part) or sender.get("username")

    message_id = message.get("message_id")
    await handle_inbound(
        session,
        channel=Channel.TELEGRAM,
        external_id=str(chat["id"]),
        text=text,
        display_name=display_name,
        external_message_id=str(message_id) if message_id is not None else None,
    )
    await session.commit()

    return {"ok": True}
