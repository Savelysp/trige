import uuid

from fastapi import APIRouter, HTTPException, status

from app.api.deps import SessionDep
from app.schemas.tickets import MessageOut, ReplyIn, TicketDetailOut, TicketOut
from app.services import tickets as ticket_service

router = APIRouter(prefix="/tickets", tags=["tickets"])


@router.get("", response_model=list[TicketOut])
async def list_tickets(session: SessionDep) -> list[TicketOut]:
    tickets = await ticket_service.list_tickets(session)
    return [TicketOut.model_validate(ticket) for ticket in tickets]


@router.get("/{ticket_id}", response_model=TicketDetailOut)
async def get_ticket(ticket_id: uuid.UUID, session: SessionDep) -> TicketDetailOut:
    ticket = await ticket_service.get_ticket(session, ticket_id)
    if ticket is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found",
        )
    return TicketDetailOut.model_validate(ticket)


@router.post(
    "/{ticket_id}/messages",
    response_model=MessageOut,
    status_code=status.HTTP_201_CREATED,
)
async def reply(
    ticket_id: uuid.UUID,
    payload: ReplyIn,
    session: SessionDep,
) -> MessageOut:
    message = await ticket_service.add_operator_reply(
        session,
        ticket_id=ticket_id,
        body_text=payload.body_text,
    )
    if message is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found",
        )

    await session.commit()
    return MessageOut.model_validate(message)
