"""Tests for password reset via CSPRNG OTP."""

import json
import uuid
from typing import Any

import psycopg
from fastapi.testclient import TestClient

from app.core.redis_client import get_redis
from tests.auth.helpers import browser_headers

URL_REQUEST = "/api/v1/auth/password-reset/request-otp"
URL_VERIFY = "/api/v1/auth/password-reset/verify"


def test_password_reset_user_not_found(api: TestClient) -> None:
    resp = api.post(
        URL_REQUEST, json={"email": "nonexistent@example.com"}, headers=browser_headers()
    )
    assert resp.status_code == 404
    data = resp.json()
    assert data["error"]["code"] == "USER_NOT_FOUND"
    assert "User email not found" in data["message"]


def test_password_reset_flow_with_otp_and_cooldown(
    api: TestClient,
    db_admin: "psycopg.Connection[Any]",
    password_hash: str,
) -> None:
    client = get_redis()
    # Create test user
    uid = str(uuid.uuid4())
    email = f"reset_{uuid.uuid4().hex[:6]}@example.com"
    db_admin.execute(
        "INSERT INTO users (id, email, full_name, status, account_type) VALUES (%s, %s, 'Reset User', 'ACTIVE', 'TENANT')",
        (uid, email),
    )
    db_admin.execute(
        "INSERT INTO user_credentials (user_id, password_hash) VALUES (%s, %s)",
        (uid, password_hash),
    )

    # 1. Request OTP
    resp = api.post(URL_REQUEST, json={"email": email}, headers=browser_headers())
    assert resp.status_code == 200
    res_data = resp.json()["data"]
    assert res_data["status"] == "otp_sent"
    assert res_data["cooldown_seconds"] == 30

    # 2. Test 30-sec cooldown prevents immediate second request
    resp_again = api.post(URL_REQUEST, json={"email": email}, headers=browser_headers())
    assert resp_again.status_code == 429
    assert resp_again.json()["error"]["code"] == "TOO_MANY_REQUESTS"

    # 3. Retrieve stored OTP from Redis for testing
    raw = client.get(f"otp_reset:{email}")
    assert raw is not None
    otp_data = json.loads(raw)
    stored_hash = otp_data["hash"]

    # Test invalid OTP
    bad_verify = api.post(
        URL_VERIFY,
        json={"email": email, "otp": "000000", "new_password": "NewStrongPassword123!"},
        headers=browser_headers(),
    )
    assert bad_verify.status_code == 400
    assert bad_verify.json()["error"]["code"] == "INVALID_OTP"

    # Find the actual 6-digit code matching the hash
    from app.auth.password_reset import _hash_otp

    correct_otp = None
    for i in range(1000000):
        candidate = f"{i:06d}"
        if _hash_otp(email, candidate) == stored_hash:
            correct_otp = candidate
            break
    assert correct_otp is not None

    # 4. Verify with correct OTP and reset password
    good_verify = api.post(
        URL_VERIFY,
        json={"email": email, "otp": correct_otp, "new_password": "NewStrongPassword123!"},
        headers=browser_headers(),
    )
    assert good_verify.status_code == 200
    assert good_verify.json()["data"]["status"] == "password_reset_success"

    # OTP key and cooldown should be deleted
    assert client.get(f"otp_reset:{email}") is None
