from sqlalchemy import Table, UniqueConstraint

from app.db.base import Base
from app.models import ClientChannel, Message, Ticket, User


def _unique_columns(table: Table) -> set[str]:
    constraint = next(c for c in table.constraints if isinstance(c, UniqueConstraint))
    return {column.name for column in constraint.columns}


def test_schema_registers_all_tables() -> None:
    assert set(Base.metadata.tables) == {
        "users",
        "clients",
        "client_channels",
        "tickets",
        "messages",
    }


def test_users_table_metadata() -> None:
    table = User.__table__

    assert set(table.columns.keys()) == {
        "id",
        "email",
        "password_hash",
        "full_name",
        "role",
        "is_active",
        "last_login_at",
        "created_at",
        "updated_at",
    }
    assert table.c.email.nullable is False
    assert table.c.last_login_at.nullable is True
    assert table.c.role.type.enums == ["admin", "supervisor", "operator"]
    assert {"pk_users", "uq_users_email"} <= {c.name for c in table.constraints}


def test_client_channel_is_unique_per_channel() -> None:
    assert _unique_columns(ClientChannel.__table__) == {"channel", "external_id"}


def test_ticket_columns_are_minimal() -> None:
    assert set(Ticket.__table__.columns.keys()) == {
        "id",
        "client_channel_id",
        "subject",
        "status",
        "last_message_at",
        "created_at",
        "updated_at",
    }


def test_message_columns() -> None:
    assert set(Message.__table__.columns.keys()) == {
        "id",
        "ticket_id",
        "author_type",
        "author_user_id",
        "external_message_id",
        "body_text",
        "status",
        "error",
        "sent_at",
        "created_at",
    }


def test_message_external_id_is_unique_per_ticket() -> None:
    assert _unique_columns(Message.__table__) == {"ticket_id", "external_message_id"}


def test_ticket_status_enum() -> None:
    assert Ticket.__table__.c.status.type.enums == [
        "new",
        "open",
        "pending",
        "resolved",
        "closed",
    ]


def test_ticket_fk_is_restrict() -> None:
    assert next(iter(Ticket.__table__.c.client_channel_id.foreign_keys)).ondelete == "RESTRICT"


def test_channel_lives_only_on_client_channel() -> None:
    assert "channel" not in Ticket.__table__.c
    assert "client_id" not in Ticket.__table__.c
    assert "channel" not in Message.__table__.c
