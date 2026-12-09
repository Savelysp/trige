import argparse
import asyncio

from sqlalchemy import select

from app.core.security import hash_password
from app.db.session import create_db_engine, create_db_sessionmaker
from app.models import User
from app.models.enums import UserRole


async def seed_user(
    *,
    email: str,
    password: str,
    full_name: str,
    role: UserRole,
) -> None:
    engine = create_db_engine()
    try:
        async with create_db_sessionmaker(engine)() as session:
            existing = await session.scalar(select(User).where(User.email == email.lower()))
            if existing is not None:
                print(f"user {email} already exists")
                return

            session.add(
                User(
                    email=email.lower(),
                    password_hash=hash_password(password),
                    full_name=full_name,
                    role=role,
                )
            )
            await session.commit()
            print(f"created {email} with role {role.value}")
    finally:
        await engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a Trige user")
    parser.add_argument("--email", required=True)
    parser.add_argument("--password", required=True)
    parser.add_argument("--full-name", default="Operator")
    parser.add_argument(
        "--role",
        choices=[role.value for role in UserRole],
        default=UserRole.OPERATOR.value,
    )
    args = parser.parse_args()

    asyncio.run(
        seed_user(
            email=args.email,
            password=args.password,
            full_name=args.full_name,
            role=UserRole(args.role),
        )
    )


if __name__ == "__main__":
    main()
