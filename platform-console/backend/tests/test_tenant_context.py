import uuid

import pytest

from app.tenancy.context import TenantContext

ORG, WS, USER = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()


def test_workspace_requires_organization() -> None:
    with pytest.raises(ValueError, match="requires organization_id"):
        TenantContext(workspace_id=WS)


def test_empty_context_is_rejected() -> None:
    with pytest.raises(ValueError, match="empty tenant context"):
        TenantContext()


@pytest.mark.parametrize(
    "kwargs",
    [
        {"organization_id": ORG},
        {"organization_id": ORG, "workspace_id": WS},
        {"organization_id": ORG, "workspace_id": WS, "user_id": USER},
        {"user_id": USER},
    ],
)
def test_valid_contexts(kwargs: dict[str, uuid.UUID]) -> None:
    assert TenantContext(**kwargs) == TenantContext(**kwargs)


def test_context_is_immutable() -> None:
    ctx = TenantContext(organization_id=ORG)
    with pytest.raises(AttributeError):
        ctx.workspace_id = WS  # type: ignore[misc]
