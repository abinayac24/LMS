"""Password hashing with Argon2id (memory-hard; OWASP's first choice).

The library defaults (RFC 9106 low-memory profile: 64 MiB, 3 passes, 4 lanes) are used on purpose,
and `needs_rehash` lets a later cost increase upgrade stored hashes at the next successful login.

Timing: when a login names an account that does not exist (or cannot log in here) the service
still runs `verify_against_dummy`, so the response time does not reveal whether the email exists.
"""

import secrets
from functools import lru_cache

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(stored_hash: str, password: str) -> bool:
    """True only for a matching password. A malformed stored hash is simply 'no match'."""
    try:
        return _hasher.verify(stored_hash, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def needs_rehash(stored_hash: str) -> bool:
    try:
        return _hasher.check_needs_rehash(stored_hash)
    except InvalidHashError:
        return True


@lru_cache(maxsize=1)
def _dummy_hash() -> str:
    # Computed once per process from random input; never matches any real password.
    return _hasher.hash(secrets.token_urlsafe(32))


def verify_against_dummy(password: str) -> None:
    """Spend the same time as a real verification, for accounts that cannot log in."""
    verify_password(_dummy_hash(), password)
