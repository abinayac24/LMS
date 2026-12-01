"""Create (or reset the password of) a Platform Administrator. Run on the server, by an operator:

    docker compose exec backend python -m app.scripts.create_platform_admin \\
        --email ops@example.com --name "Platform Owner"

The password is read from the terminal (hidden, asked twice) or, for automation, from the
``PLATFORM_ADMIN_PASSWORD`` environment variable. There is no default account and no password in
the source or the migrations. It connects as the schema owner (``MIGRATION_DATABASE_URL``) and,
like the API, sets the platform flag that the platform tables' row level security requires.

``--reset-password`` changes the password of an existing admin (and clears any lock-out).
"""

import argparse
import asyncio
import getpass
import os
import sys

from sqlalchemy import select, update

from app.core.config import get_settings
from app.core.errors import ValidationFailedError
from app.db.tenant_context import bind_platform
from app.modules.auth.passwords import check_password_strength, hash_password
from app.modules.platform.models import PlatformAdmin
from app.scripts._db import owner_engine, owner_session_factory


def _password() -> str:
    env = os.environ.get("PLATFORM_ADMIN_PASSWORD")
    if env:
        return env
    first = getpass.getpass("Password: ")
    if first != getpass.getpass("Repeat password: "):
        raise SystemExit("The passwords do not match.")
    return first


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--email", required=True)
    parser.add_argument("--name", default="Platform Administrator")
    parser.add_argument("--reset-password", action="store_true")
    args = parser.parse_args()
    email = args.email.strip().lower()
    if "@" not in email:
        raise SystemExit("Enter a valid email address.")

    password = _password()
    try:
        check_password_strength(password)
    except ValidationFailedError:
        raise SystemExit("Password too weak: use 10+ characters with letters and digits.") from None
    if len(password) < 12:
        raise SystemExit("Platform administrators need a password of at least 12 characters.")
    password_hash = await hash_password(password)

    engine = owner_engine(get_settings())
    try:
        async with owner_session_factory(engine)() as session:
            await bind_platform(session)
            existing = await session.scalar(
                select(PlatformAdmin).where(PlatformAdmin.email == email)
            )
            if existing is None:
                session.add(
                    PlatformAdmin(email=email, full_name=args.name, password_hash=password_hash)
                )
                print(f"Created platform administrator {email}.")
            elif args.reset_password:
                await session.execute(
                    update(PlatformAdmin)
                    .where(PlatformAdmin.id == existing.id)
                    .values(password_hash=password_hash, failed_attempts=0, locked_until=None)
                )
                print(f"Password reset for {email}.")
            else:
                print(f"{email} already exists (use --reset-password to change the password).")
                sys.exit(1)
            await session.commit()
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
