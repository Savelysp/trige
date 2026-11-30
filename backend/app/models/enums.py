from enum import StrEnum

from sqlalchemy import Enum


class UserRole(StrEnum):
    ADMIN = "admin"
    SUPERVISOR = "supervisor"
    OPERATOR = "operator"


class Channel(StrEnum):
    TELEGRAM = "telegram"
    VIBER = "viber"
    EMAIL = "email"


class TicketStatus(StrEnum):
    NEW = "new"
    OPEN = "open"
    PENDING = "pending"
    RESOLVED = "resolved"
    CLOSED = "closed"


class TicketPriority(StrEnum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


class MessageDirection(StrEnum):
    INBOUND = "inbound"
    OUTBOUND = "outbound"


class MessageAuthorType(StrEnum):
    CLIENT = "client"
    OPERATOR = "operator"
    SYSTEM = "system"


class MessageStatus(StrEnum):
    RECEIVED = "received"
    QUEUED = "queued"
    SENT = "sent"
    DELIVERED = "delivered"
    FAILED = "failed"


def enum_type(enum_cls: type[StrEnum], name: str) -> Enum:
    return Enum(
        enum_cls,
        name=name,
        values_callable=lambda enum: [item.value for item in enum],
    )


user_role_enum = enum_type(UserRole, "user_role")
channel_enum = enum_type(Channel, "channel")
ticket_status_enum = enum_type(TicketStatus, "ticket_status")
ticket_priority_enum = enum_type(TicketPriority, "ticket_priority")
message_direction_enum = enum_type(MessageDirection, "message_direction")
message_author_type_enum = enum_type(MessageAuthorType, "message_author_type")
message_status_enum = enum_type(MessageStatus, "message_status")
