"""License rules that need no database: key format, status, overrides, signing."""

import base64
from datetime import UTC, datetime, timedelta

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from app.core.exceptions import AppError
from app.platform_admin import licenses


def test_generated_keys_have_the_documented_shape_and_pass_their_own_check() -> None:
    for _ in range(200):
        key = licenses.generate_key("HGU")
        assert key.startswith("AGNO-HGU-") and len(key) == len("AGNO-HGU-XXXX-XXXX")
        assert licenses.is_valid_key(key)
        tail = key.split("-", 2)[2]  # the random part: no look-alike characters (0 O 1 I)
        assert not set("0O1I") & set(tail)


def test_a_mistyped_key_is_rejected() -> None:
    key = licenses.generate_key("HGU")
    tail = key[-1]
    other = "A" if tail != "A" else "B"
    assert not licenses.is_valid_key(key[:-1] + other)
    assert not licenses.is_valid_key("AGNO-HGU-ABCD")
    assert not licenses.is_valid_key("NOPE-HGU-ABCD-EFGH")


def test_org_prefix_uses_the_organization_code_or_a_generic_tag() -> None:
    assert licenses.org_prefix("hgu-college") == "HGU"
    assert licenses.org_prefix("A") == "ORG"
    assert licenses.org_prefix(None) == "ORG"


def test_masking_hides_the_middle_of_the_key() -> None:
    assert licenses.mask_key("AGNO-HGU-ABCD-EFGH") == "AGNO-HGU-••••-EFGH"


@pytest.mark.parametrize(
    ("lic", "state", "shown"),
    [
        ("active", "active", "active"),
        ("active", "grace", "in_grace"),
        ("active", "restricted", "restricted"),
        ("suspended", "active", "suspended"),
        ("suspended", "restricted", "suspended"),
        ("active", None, "active"),
    ],
)
def test_the_status_shown_to_the_super_admin(lic: str, state: str | None, shown: str) -> None:
    assert licenses.license_status(license_status=lic, lifecycle_state=state) == shown


def test_overrides_adjust_limits_and_modules_without_touching_the_inputs() -> None:
    limits = {"max_students": 500, "max_staff": None, "storage_gb": 10, "max_courses": 25}
    features = {"rich_media": {"included": False, "staff": "hidden", "student": "hidden"}}
    out_limits, out_features, applied = licenses.apply_overrides(
        limits,
        features,
        [
            {"kind": "limit", "key": "max_students", "mode": "add", "value": 100},
            {"kind": "limit", "key": "max_staff", "mode": "add", "value": 5},
            {"kind": "limit", "key": "storage_gb", "mode": "set", "value": 50},
            {"kind": "limit", "key": "max_courses", "mode": "unlimited", "value": None},
            {"kind": "feature", "key": "rich_media", "mode": "enable", "value": None},
        ],
    )
    assert out_limits == {
        "max_students": 600,
        "max_staff": None,
        "storage_gb": 50,
        "max_courses": None,
    }
    assert out_features["rich_media"] == {"included": True, "staff": "full", "student": "full"}
    assert len(applied) == 5
    assert limits["max_students"] == 500 and features["rich_media"]["included"] is False


def _add(key: str, value: int) -> dict[str, object]:
    return {"kind": "limit", "key": key, "mode": "add", "value": value}


def test_adds_stack_and_the_order_of_rows_does_not_matter() -> None:
    limits: dict[str, int | None] = {"max_students": 100}
    rows = [
        _add("max_students", 50),
        _add("max_students", 20),
        {"kind": "limit", "key": "max_students", "mode": "set", "value": 200},
    ]
    forward, _, _ = licenses.apply_overrides(limits, {}, rows)
    backward, _, _ = licenses.apply_overrides(limits, {}, list(reversed(rows)))
    assert forward == backward == {"max_students": 270}  # set 200 is the start, +50 +20 on top
    only_adds, _, _ = licenses.apply_overrides(
        limits, {}, [_add("max_students", 50), _add("max_students", 20)]
    )
    assert only_adds == {"max_students": 170}


def test_unlimited_wins_and_an_unlimited_plan_stays_unlimited_under_add() -> None:
    out, _, _ = licenses.apply_overrides(
        {"max_students": 100, "max_staff": None},
        {},
        [
            _add("max_students", 50),
            {"kind": "limit", "key": "max_students", "mode": "unlimited", "value": None},
            _add("max_staff", 5),
        ],
    )
    assert out == {"max_students": None, "max_staff": None}


def _use_key(monkeypatch: pytest.MonkeyPatch) -> Ed25519PrivateKey:
    key = Ed25519PrivateKey.generate()
    seed = key.private_bytes(
        serialization.Encoding.Raw, serialization.PrivateFormat.Raw, serialization.NoEncryption()
    )

    class _S:
        license_signing_key = type(
            "K", (), {"get_secret_value": lambda self: base64.urlsafe_b64encode(seed).decode()}
        )()

    monkeypatch.setattr(licenses, "get_settings", lambda: _S())
    return key


def test_a_signed_license_verifies_and_a_tampered_one_does_not(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    key = _use_key(monkeypatch)
    now = int(datetime.now(UTC).timestamp())
    token = licenses.sign_claims(
        {"key": "AGNO-HGU-ABCD-EFGH", "kv": 1, "nbf": now, "exp": now + 3600}
    )
    claims = licenses.verify_token(token, key.public_key())
    assert claims["key"] == "AGNO-HGU-ABCD-EFGH" and claims["kv"] == 1
    head, _body, sig = token.split(".")
    forged = (
        base64.urlsafe_b64encode(b'{"key":"AGNO-HGU-ZZZZ-ZZZZ","kv":1,"nbf":0}')
        .rstrip(b"=")
        .decode()
    )
    with pytest.raises(AppError):
        licenses.verify_token(f"{head}.{forged}.{sig}", key.public_key())


def test_an_expired_or_not_yet_valid_license_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    key = _use_key(monkeypatch)
    now = datetime.now(UTC)
    token = licenses.sign_claims({"nbf": int(now.timestamp()), "exp": int(now.timestamp()) + 60})
    with pytest.raises(AppError):
        licenses.verify_token(token, key.public_key(), now=now + timedelta(hours=1))
    with pytest.raises(AppError):
        licenses.verify_token(token, key.public_key(), now=now - timedelta(hours=1))


def test_signing_without_a_configured_key_answers_503(monkeypatch: pytest.MonkeyPatch) -> None:
    class _S:
        license_signing_key = None

    monkeypatch.setattr(licenses, "get_settings", lambda: _S())
    with pytest.raises(AppError) as err:
        licenses.sign_claims({"x": 1})
    assert err.value.status_code == 503
