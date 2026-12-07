import uuid

from pydantic import BaseModel, Field

from app.models.enums import Channel


class InboundIn(BaseModel):
    channel: Channel
    external_id: str = Field(min_length=1, max_length=320)
    text: str
    display_name: str | None = Field(default=None, max_length=200)


class InboundOut(BaseModel):
    ticket_id: uuid.UUID
    message_id: uuid.UUID
    client_created: bool
    ticket_created: bool
