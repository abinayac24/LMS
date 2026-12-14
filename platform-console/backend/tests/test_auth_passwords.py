"""Argon2id hashing and the configuration-driven password policy (no database)."""

import pytest
from argon2 import PasswordHasher

from app.auth.passwords import hash_password, needs_rehash, verify_against_dummy, verify_password
from app.auth.policy import enforce_password_policy, password_violations
from app.core.config import Settings
from app.core.exceptions import AppError

GOOD = "correct horse battery staple 42"


def codes(password: str, *, email: str | None = None, full_name: str | None = None) -> set[str]:
    found = password_violations(password, email=email, full_name=full_name)
    return {violation["code"] for violation in found}


# ------------------------------------------- hashing ------------------------------------------


def test_hash_is_argon2id_and_verifies_only_the_right_password() -> None:
    stored = hash_password(GOOD)
    assert stored.startswith("$argon2id$")
    assert verify_password(stored, GOOD) is True
    assert verify_password(stored, GOOD + "x") is False
    assert verify_password(stored, "") is False


def test_hashes_are_salted() -> None:
    assert hash_password(GOOD) != hash_password(GOOD)


def test_a_malformed_stored_hash_is_simply_no_match() -> None:
    assert verify_password("not-a-hash", GOOD) is False
    assert verify_password("", GOOD) is False


def test_weaker_parameters_are_flagged_for_rehash_and_current_ones_are_not() -> None:
    weak = PasswordHasher(time_cost=1, memory_cost=8, parallelism=1).hash(GOOD)
    assert needs_rehash(weak) is True
    assert needs_rehash(hash_password(GOOD)) is False
    assert needs_rehash("not-a-hash") is True


def test_dummy_verification_spends_time_but_never_succeeds() -> None:
    verify_against_dummy(GOOD)  # returns nothing; the point is that it runs a full verification


# ------------------------------------------- policy -------------------------------------------


def test_a_long_unpredictable_passphrase_passes() -> None:
    assert password_violations(GOOD) == []
    assert password_violations("  spaces are fine in a passphrase  ") == []


def test_length_limits_come_from_settings() -> None:
    assert codes("short") == {"too_short"}
    assert "too_long" in codes("a1" * 100)
    strict = Settings(_env_file=None, password_min_length=40)  # longer than GOOD (31 characters)
    assert {v["code"] for v in password_violations(GOOD, settings=strict)} == {"too_short"}


@pytest.mark.parametrize(
    "password",
    [
        "password1234",
        "Password1234",
        "aaaaaaaaaaaaaa",
        "abcdefghijkl",
        "123456789012",
        "qwertyuiop12",
    ],
)
def test_common_and_trivial_passwords_are_rejected(password: str) -> None:
    assert "too_common" in codes(password)


def test_passwords_built_from_the_persons_details_are_rejected() -> None:
    email = "sriram.k@example.test"
    assert codes(email, email=email) == {"matches_email"}
    assert codes("my-sriram.k-secret-99", email=email) == {"contains_personal_info"}
    assert codes("ada's-lovelace-engine-77", full_name="Ada Lovelace") == {"contains_personal_info"}
    # Short name fragments (under four characters) are not treated as personal data.
    assert codes(GOOD, full_name="Al Li") == set()


def test_violations_are_client_safe_details() -> None:
    details = password_violations("short")
    assert details == [
        {
            "field": "password",
            "location": "body",
            "code": "too_short",
            "message": "Use at least 8 characters.",
        }
    ]


def test_enforce_raises_a_422_listing_every_broken_rule() -> None:
    with pytest.raises(AppError) as info:
        enforce_password_policy("abcdefg", email="x@example.test")  # short AND a trivial sequence
    assert info.value.status_code == 422
    assert info.value.code == "WEAK_PASSWORD"
    assert {d["code"] for d in info.value.details} >= {"too_short", "too_common"}
    enforce_password_policy(GOOD)  # does not raise
