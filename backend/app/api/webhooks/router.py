from fastapi import APIRouter

from app.api.webhooks import telegram

router = APIRouter(prefix="/webhooks")
router.include_router(telegram.router)
