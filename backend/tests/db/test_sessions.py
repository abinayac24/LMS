"""auth_sessions, refresh_tokens and user_credentials: who can read, rotate and revoke (ADR-0025).

The app role (user-only tenant context) may list and revoke the caller's OWN sessions; the auth
role rotates tokens and revokes a whole family when a rotated token is reused. Nobody can revive a
revoked session, delete a token, or touch another user's rows.
"""

import uuid
from typing import Any

import psycopg
from sqlalchemy import Engine, text

from app.tenancy.context import TenantContext
from scripts import seed_test_tenants as s
from tests.db.helpers import (
    CHECK_VIOLATION,
    FK_VIOLATION,
    RESTRICT_VIOLATION,
    RLS_OR_PRIVILEGE,
    UNIQUE_VIOLATION,
    auth_tx,
    expect_error,
    expect_pg_error,
    rowcount,
    rows,
    scalar,
    tenant_tx,
)

USER_ONLY_A1 = TenantContext(user_id=s.USER_A1)
USER_ONLY_B1 = TenantContext(user_id=s.USER_B1)


def ids(session_rows: list[tuple[Any, ...]]) -> set[Any]:
    return {row[0] for row in session_rows}


# ------------------------------------- app role: own sessions --------------------------------


def test_user_sees_only_their_own_sessions(app_engine: Engine) -> None:
    with tenant_tx(USER_ONLY_A1, app_engine) as session:
        assert ids(rows(session, "SELECT id FROM auth_sessions")) == {
            s.SESSION_A1,
            s.SESSION_A1_REVOKED,
        }
    with tenant_tx(USER_ONLY_B1, app_engine) as session:
        assert ids(rows(session, "SELECT id FROM auth_sessions")) == {s.SESSION_B1}
    # A workspace/organization context without a user sees no sessions at all.
    with tenant_tx(TenantContext(s.ORG_A, s.WS_A1), app_engine) as session:
        assert scalar(session, "SELECT count(*) FROM auth_sessions") == 0


REVOKE = "UPDATE auth_sessions SET revoked_at = now(), revoked_reason = :reason WHERE id = :id"


def test_user_can_revoke_their_own_active_session_only(app_engine: Engine) -> None:
    with tenant_tx(USER_ONLY_A1, app_engine) as session:
        assert rowcount(session, REVOKE, reason="user_revoked", id=s.SESSION_A1) == 1
        # Someone else's session is invisible, so nothing matches.
        assert rowcount(session, REVOKE, reason="user_revoked", id=s.SESSION_B1) == 0
        # Already revoked: not matched again.
        assert rowcount(session, REVOKE, reason="user_revoked", id=s.SESSION_A1_REVOKED) == 0


def test_user_cannot_pick_another_reason_or_edit_other_columns(app_engine: Engine) -> None:
    with tenant_tx(USER_ONLY_A1, app_engine) as session:
        expect_error(session, REVOKE, RLS_OR_PRIVILEGE, reason="logout", id=s.SESSION_A1)
        expect_error(
            session,
            "UPDATE auth_sessions SET expires_at = now() + interval '90 days' WHERE id = :id",
            RLS_OR_PRIVILEGE,
            id=s.SESSION_A1,
        )
        expect_error(
            session,
            "INSERT INTO auth_sessions (user_id, audience, expires_at)"
            " VALUES (:u, 'tenant', now() + interval '1 day')",
            RLS_OR_PRIVILEGE,
            u=s.USER_A1,
        )
        expect_error(session, "DELETE FROM auth_sessions", RLS_OR_PRIVILEGE)


def test_a_revoked_session_can_never_be_revived(admin: "psycopg.Connection[Any]") -> None:
    expect_pg_error(
        admin,
        "UPDATE auth_sessions SET revoked_at = NULL, revoked_reason = NULL WHERE id = %s",
        (s.SESSION_A1_REVOKED,),
        RESTRICT_VIOLATION,
    )
    expect_pg_error(
        admin,
        "UPDATE auth_sessions SET revoked_reason = 'admin_revoked' WHERE id = %s",
        (s.SESSION_A1_REVOKED,),
        RESTRICT_VIOLATION,
    )


def test_session_identity_columns_are_immutable(admin: "psycopg.Connection[Any]") -> None:
    for column, value in (("user_id", s.USER_B1), ("audience", "platform")):
        expect_pg_error(
            admin,
            f"UPDATE auth_sessions SET {column} = %s WHERE id = %s",
            (value, s.SESSION_A1),
            RESTRICT_VIOLATION,
        )


# --------------------------------- refresh tokens: integrity ---------------------------------


def test_refresh_token_must_share_its_sessions_user(admin: "psycopg.Connection[Any]") -> None:
    expect_pg_error(
        admin,
        "INSERT INTO refresh_tokens (session_id, user_id, token_hash, expires_at)"
        " VALUES (%s, %s, %s, now() + interval '1 day')",
        (s.SESSION_A1, s.USER_B1, "1" * 64),
        FK_VIOLATION,
    )


def test_refresh_token_hash_is_a_unique_sha256_hex_string(
    admin: "psycopg.Connection[Any]",
) -> None:
    insert = (
        "INSERT INTO refresh_tokens (session_id, user_id, token_hash, expires_at)"
        " VALUES (%s, %s, %s, now() + interval '1 day')"
    )
    expect_pg_error(admin, insert, (s.SESSION_A1, s.USER_A1, "plaintext-token"), CHECK_VIOLATION)
    expect_pg_error(
        admin,
        insert,
        (s.SESSION_A1, s.USER_A1, s.sha256_hex(s.REFRESH_RAW["a1_current"])),
        UNIQUE_VIOLATION,
    )


def test_refresh_token_identity_is_immutable(admin: "psycopg.Connection[Any]") -> None:
    expect_pg_error(
        admin,
        "UPDATE refresh_tokens SET token_hash = %s WHERE id = %s",
        ("2" * 64, s.REFRESH_A1_CURRENT_ID),
        RESTRICT_VIOLATION,
    )


# ------------------------------- auth role: rotation and reuse -------------------------------


def test_rotation_issues_a_new_token_and_marks_the_old_one_used(auth_engine: Engine) -> None:
    presented = s.sha256_hex(s.REFRESH_RAW["a1_current"])
    new_id = uuid.uuid4()
    with auth_tx(auth_engine, auth_refresh_hash=presented, auth_user_id=s.USER_A1) as session:
        session.execute(
            text(
                "INSERT INTO refresh_tokens (id, session_id, user_id, token_hash, expires_at)"
                " VALUES (:id, :sid, :uid, :hash, now() + interval '14 days')"
            ),
            {"id": new_id, "sid": s.SESSION_A1, "uid": s.USER_A1, "hash": "3" * 64},
        )
        assert (
            rowcount(
                session,
                "UPDATE refresh_tokens SET used_at = now(), replaced_by = :new"
                " WHERE token_hash = :hash AND used_at IS NULL",
                new=new_id,
                hash=presented,
            )
            == 1
        )
        # Presenting it again finds it already used: the service treats that as reuse.
        assert scalar(
            session,
            "SELECT used_at IS NOT NULL FROM refresh_tokens WHERE token_hash = :h",
            h=presented,
        )


def test_reuse_of_a_rotated_token_revokes_the_whole_session(auth_engine: Engine) -> None:
    reused = s.sha256_hex(s.REFRESH_RAW["a1_used"])
    with auth_tx(auth_engine, auth_refresh_hash=reused) as session:
        assert scalar(
            session,
            "SELECT used_at IS NOT NULL FROM refresh_tokens WHERE token_hash = :h",
            h=reused,
        )
        # The session is reachable through the presented token alone (no user key needed).
        assert (
            rowcount(
                session,
                "UPDATE auth_sessions SET revoked_at = now(), revoked_reason = 'reuse_detected'"
                " WHERE id = :sid AND revoked_at IS NULL",
                sid=s.SESSION_A1,
            )
            == 1
        )
        expect_error(
            session,
            "UPDATE auth_sessions SET revoked_reason = 'logout' WHERE id = :sid",
            RESTRICT_VIOLATION,
            sid=s.SESSION_A1,
        )


def test_auth_role_cannot_create_sessions_or_tokens_for_another_user(auth_engine: Engine) -> None:
    with auth_tx(auth_engine, auth_user_id=s.USER_A1) as session:
        expect_error(
            session,
            "INSERT INTO auth_sessions (user_id, audience, expires_at)"
            " VALUES (:u, 'tenant', now() + interval '1 day')",
            RLS_OR_PRIVILEGE,
            u=s.USER_B1,
        )
        expect_error(
            session,
            "INSERT INTO refresh_tokens (session_id, user_id, token_hash, expires_at)"
            " VALUES (:sid, :uid, :hash, now() + interval '1 day')",
            RLS_OR_PRIVILEGE,
            sid=s.SESSION_B1,
            uid=s.USER_B1,
            hash="4" * 64,
        )


def test_auth_role_records_failed_attempts_for_the_keyed_user_only(auth_engine: Engine) -> None:
    bump = "UPDATE user_credentials SET failed_attempts = failed_attempts + 1 WHERE user_id = :u"
    with auth_tx(auth_engine, auth_user_id=s.USER_A1) as session:
        assert rowcount(session, bump, u=s.USER_A1) == 1
        assert rowcount(session, bump, u=s.USER_B1) == 0
        assert (
            scalar(
                session,
                "SELECT failed_attempts FROM user_credentials WHERE user_id = :u",
                u=s.USER_A1,
            )
            == 1
        )
