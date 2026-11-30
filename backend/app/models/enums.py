from enum import StrEnum

from sqlalchemy import Enum


class UserRole(StrEnum):
    ADMIN = "admin"
    SUPERVISOR = "supervisor"
    OPERATOR = "operator"


user_role_enum = Enum(
    UserRole,
    name="user_role",
    values_callable=lambda enum: [item.value for item in enum],
)
