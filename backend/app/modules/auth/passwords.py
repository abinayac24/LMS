"""Argon2id password hashing (argon2-cffi's PasswordHasher defaults to Argon2id).

Hashing is CPU-bound, so it runs in a worker thread to keep the event loop responsive.
"""

import asyncio
import secrets
import string
from functools import lru_cache

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

from app.core.errors import ValidationFailedError

_hasher = PasswordHasher()


@lru_cache
def _dummy_hash() -> str:
    # Verified against when the account does not exist, to equalize response timing.
    return _hasher.hash("timing-equalizer-not-a-real-password")


async def hash_password(password: str) -> str:
    return await asyncio.to_thread(_hasher.hash, password)


async def verify_password(password_hash: str, password: str) -> bool:
    try:
        return bool(await asyncio.to_thread(_hasher.verify, password_hash, password))
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


async def verify_dummy(password: str) -> None:
    await verify_password(_dummy_hash(), password)


def needs_rehash(password_hash: str) -> bool:
    return _hasher.check_needs_rehash(password_hash)


MIN_PASSWORD_LENGTH = 10


def generate_password() -> str:
    """Random 14-character temporary password with upper, lower and digit characters."""
    alphabet = string.ascii_letters + string.digits
    while True:
        pw = "".join(secrets.choice(alphabet) for _ in range(14))
        if (
            any(c.islower() for c in pw)
            and any(c.isupper() for c in pw)
            and any(c.isdigit() for c in pw)
        ):
            return pw


def check_password_strength(password: str, field: str = "password") -> None:
    if (
        len(password) < MIN_PASSWORD_LENGTH
        or not any(c.isalpha() for c in password)
        or not any(c.isdigit() for c in password)
    ):
        raise ValidationFailedError(
            "Password too weak",
            details=[
                {
                    "field": field,
                    "message": f"Use {MIN_PASSWORD_LENGTH}+ characters with letters and digits",
                }
            ],
        )
