import uuid
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import CurrentUser, SessionDep
from app.models.enums import Channel, TicketStatus
from app.schemas.tickets import (
    MessageOut,
    ReplyIn,
    TicketDetailOut,
    TicketOut,
    TicketUpdateIn,
)
from app.services import tickets as ticket_service

router = APIRouter(prefix="/tickets", tags=["tickets"])


@router.get("", response_model=list[TicketOut])
async def list_tickets(
    session: SessionDep,
    _user: CurrentUser,
    ticket_status: Annotated[TicketStatus | None, Query(alias="status")] = None,
    channel: Channel | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[TicketOut]:
    tickets = await ticket_service.list_tickets(
        session,
        status=ticket_status,
        channel=channel,
        limit=limit,
        offset=offset,
    )
    return [TicketOut.model_validate(ticket) for ticket in tickets]


@router.get("/{ticket_id}", response_model=TicketDetailOut)
async def get_ticket(
    ticket_id: uuid.UUID,
    session: SessionDep,
    _user: CurrentUser,
) -> TicketDetailOut:
    ticket = await ticket_service.get_ticket(session, ticket_id)
    if ticket is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found",
        )
    return TicketDetailOut.model_validate(ticket)


@router.patch("/{ticket_id}", response_model=TicketOut)
async def update_ticket(
    ticket_id: uuid.UUID,
    payload: TicketUpdateIn,
    session: SessionDep,
    _user: CurrentUser,
) -> TicketOut:
    ticket = await ticket_service.update_ticket_status(
        session,
        ticket_id=ticket_id,
        status=payload.status,
    )
    if ticket is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found",
        )

    await session.commit()
    return TicketOut.model_validate(ticket)


@router.post(
    "/{ticket_id}/messages",
    response_model=MessageOut,
    status_code=status.HTTP_201_CREATED,
)
async def reply(
    ticket_id: uuid.UUID,
    payload: ReplyIn,
    session: SessionDep,
    user: CurrentUser,
) -> MessageOut:
    message = await ticket_service.add_operator_reply(
        session,
        ticket_id=ticket_id,
        body_text=payload.body_text,
        author_user_id=user.id,
    )
    if message is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found",
        )

    message = await ticket_service.deliver_message(session, message)
    await session.commit()
    return MessageOut.model_validate(message)
