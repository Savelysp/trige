from fastapi import APIRouter

from app.api.deps import SessionDep
from app.schemas.inbound import InboundIn, InboundOut
from app.services.inbound import handle_inbound

router = APIRouter(prefix="/dev", tags=["dev"])


@router.post("/inbound", response_model=InboundOut, status_code=201)
async def dev_inbound(payload: InboundIn, session: SessionDep) -> InboundOut:
    result = await handle_inbound(
        session,
        channel=payload.channel,
        external_id=payload.external_id,
        text=payload.text,
        display_name=payload.display_name,
    )
    await session.commit()

    return InboundOut(
        ticket_id=result.ticket.id,
        message_id=result.message.id,
        client_created=result.client_created,
        ticket_created=result.ticket_created,
    )
