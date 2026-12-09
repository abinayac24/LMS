"""Retry is only offered, and only accepted, while the platform approves the package.

A package whose approval was revoked after an import failed must not look retryable: the state says why, a keyless
retry is refused with RETRY_BLOCKED (never a silent "started"), a keyed retry is refused as not available, no course
is created, and after the platform approves again Retry works exactly once. The worker-side recheck is covered by
``test_dataset_worker_e2e``; here the job is run in-process the same way the other dataset tests do.
"""

import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from httpx import AsyncClient

from tests.integration.conftest import TenantData, access_token, running_app
from tests.integration.governance_helpers import grant
from tests.integration.test_dataset_governance_api import Sessions, add_external
from tests.integration.test_dataset_governance_authority_api import gov_path, platform_for
from tests.integration.test_dataset_setup import count, make_default_dir, run_job, save
from tests.integration.test_institution_people import Client

pytestmark = pytest.mark.integration


async def test_retry_is_blocked_while_approval_is_revoked_and_recovers_once_after_reapproval(
    api: AsyncClient,
    make_tenant: Callable[..., Any],
    owner_sessions: Sessions,
    app_sessions: Sessions,
    tmp_path: Path,
) -> None:
    a: TenantData = await make_tenant()
    b: TenantData = await make_tenant()
    root = make_default_dir(tmp_path)
    key = f"rtg-{uuid.uuid4().hex[:8]}"
    sha = add_external(root, key)
    await grant(owner_sessions, root, key, sha)
    async with running_app(default_dataset_dir=str(root)) as (_, http):
        admin = Client(http, a, await access_token(http, a, "admin"))  # type: ignore[arg-type]
        admin_b = Client(http, b, await access_token(http, b, "admin"))  # type: ignore[arg-type]
        await save(admin, "default", "manual")
        started = await admin.call("POST", "/dataset-setup/start", {"keys": [key]})
        assert started.status_code == 202, started.text
        item = started.json()["data"]["items"][0]

        # the platform withdraws approval after the job was queued: the job fails (worker recheck)
        platform = await platform_for(http, owner_sessions)
        await platform.ok(
            "POST", gov_path(key, "/decision"), {"decision": "revoked", "reason": "licence withdrawn"}, 201
        )
        assert await run_job(app_sessions, root, a, item) == "failed"
        assert await count(owner_sessions, a, "courses") == 0

        # the state says the item cannot be retried, and why
        failed = (await admin.ok("GET", "/dataset-setup"))["items"][0]
        assert failed["status"] == "failed" and failed["governanceRevoked"] is True
        assert failed["retryable"] is False
        assert failed["retryBlockedReason"] == "GOVERNANCE_REVOKED"

        # a retry is refused, with an explicit code, and queues nothing
        blocked = await admin.call("POST", "/dataset-setup/retry")
        assert blocked.status_code == 422, blocked.text
        assert blocked.json()["error"]["code"] == "RETRY_BLOCKED"
        assert blocked.json()["error"]["details"] == [{"key": key, "reason": "GOVERNANCE_REVOKED"}]
        keyed = await admin.call("POST", "/dataset-setup/retry", {"keys": [key]})
        assert keyed.status_code == 422 and keyed.json()["error"]["code"] == "DATASET_NOT_AVAILABLE"
        # a plain start is refused the same way
        assert (await admin.call("POST", "/dataset-setup/start", {"keys": [key]})).status_code == 422
        assert await count(owner_sessions, a, "courses") == 0
        assert await count(owner_sessions, a, "dataset_setup_items") == 1
        assert await count(owner_sessions, a, "content_imports") <= 1  # at most the package of attempt 1

        # another institution never sees this institution's failed item
        assert (await admin_b.ok("GET", "/dataset-setup"))["items"] == []

        # the platform approves again: Retry is offered and works once
        await grant(owner_sessions, root, key, sha)
        again = (await admin.ok("GET", "/dataset-setup"))["items"][0]
        assert again["retryable"] is True and again["retryBlockedReason"] is None
        retried = await admin.call("POST", "/dataset-setup/retry")
        assert retried.status_code == 202, retried.text
        item = retried.json()["data"]["items"][0]
        assert await run_job(app_sessions, root, a, item) == "completed"
        assert await count(owner_sessions, a, "courses") == 1
        assert await count(owner_sessions, a, "dataset_setup_items") == 1

        # afterwards nothing is retryable and a further retry creates no second course
        done = (await admin.ok("GET", "/dataset-setup"))["items"][0]
        assert done["status"] == "completed" and done["retryable"] is False
        assert (await admin.call("POST", "/dataset-setup/retry")).status_code == 202  # nothing failed: a no-op
        assert (await admin.call("POST", "/dataset-setup/retry", {"keys": [key]})).status_code in (202, 409, 422)
        assert await count(owner_sessions, a, "courses") == 1
    assert await count(owner_sessions, b, "courses") == 0
