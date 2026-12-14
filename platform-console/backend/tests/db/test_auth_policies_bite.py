"""Negative controls for the auth-only tables: the KEY, not the data, decides what the auth role sees.

user_credentials and refresh_tokens hold rows (a privileged role sees them), yet the auth role sees
a row only with the one correct key, and nothing with a wrong, unrelated or missing key.
"""

import uuid
from typing import Any

import psycopg
import pytest
from sqlalchemy import Engine

from scripts import seed_test_tenants as s
from tests.db.helpers import AUTH_ONLY_TABLES, auth_tx, rows, run

A1_REFRESH = s.sha256_hex(s.REFRESH_RAW["a1_current"])
B1_REFRESH = s.sha256_hex(s.REFRESH_RAW["b1"])


def visible(engine: Engine, table: str, id_column: str, **keys: object) -> set[Any]:
    with auth_tx(engine, **keys) as session:
        return {r[0] for r in rows(session, f"SELECT {id_column} FROM {table}")}


@pytest.mark.parametrize("table", AUTH_ONLY_TABLES)
def test_rows_exist_for_a_privileged_role(admin: "psycopg.Connection[Any]", table: str) -> None:
    row = run(admin, f"SELECT count(*) FROM {table}").fetchone()
    assert row is not None and row[0] > 0, "seed data must exist"


def test_credentials_visible_only_with_the_correct_user_key(auth_engine: Engine) -> None:
    assert visible(auth_engine, "user_credentials", "user_id", auth_user_id=s.USER_A1) == {
        s.USER_A1
    }
    # Wrong key: another real user's key never reveals this user's row.
    assert s.USER_A1 not in visible(
        auth_engine, "user_credentials", "user_id", auth_user_id=s.USER_B1
    )
    # Unknown key, missing key, and keys of a different kind: nothing.
    assert visible(auth_engine, "user_credentials", "user_id", auth_user_id=uuid.uuid4()) == set()
    assert visible(auth_engine, "user_credentials", "user_id") == set()
    for unrelated in (
        {"auth_email": "a1-admin@example.test"},
        {"auth_invitation_id": s.INV_WS_A1},
        {"auth_refresh_hash": A1_REFRESH},
    ):
        assert visible(auth_engine, "user_credentials", "user_id", **unrelated) == set()


def test_refresh_tokens_visible_only_with_the_correct_token_or_user_key(
    auth_engine: Engine,
) -> None:
    assert visible(auth_engine, "refresh_tokens", "id", auth_refresh_hash=A1_REFRESH) == {
        s.REFRESH_A1_CURRENT_ID
    }
    # Wrong token: another session's token never reveals this one.
    assert s.REFRESH_A1_CURRENT_ID not in visible(
        auth_engine, "refresh_tokens", "id", auth_refresh_hash=B1_REFRESH
    )
    # Unknown token, missing key, and keys of a different kind: nothing.
    assert (
        visible(auth_engine, "refresh_tokens", "id", auth_refresh_hash=s.sha256_hex("nope"))
        == set()
    )
    assert visible(auth_engine, "refresh_tokens", "id") == set()
    for unrelated in (
        {"auth_email": "a1-admin@example.test"},
        {"auth_invitation_id": s.INV_WS_A1},
    ):
        assert visible(auth_engine, "refresh_tokens", "id", **unrelated) == set()
    # The user key reveals that user's tokens, and only theirs.
    assert visible(auth_engine, "refresh_tokens", "id", auth_user_id=s.USER_B1) == {s.REFRESH_B1_ID}
