from fastapi import APIRouter

from app.api.v1 import tickets

router = APIRouter(prefix="/api/v1")
router.include_router(tickets.router)
