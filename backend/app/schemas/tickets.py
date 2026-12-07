import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import Channel, MessageAuthorType, TicketStatus


class ClientOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    display_name: str | None


class ClientChannelOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    channel: Channel
    external_id: str
    client: ClientOut


class TicketOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    subject: str
    status: TicketStatus
    last_message_at: datetime
    client_channel: ClientChannelOut


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    author_type: MessageAuthorType
    author_user_id: uuid.UUID | None
    body_text: str
    created_at: datetime


class TicketDetailOut(TicketOut):
    messages: list[MessageOut]


class ReplyIn(BaseModel):
    body_text: str = Field(min_length=1, max_length=10000)
