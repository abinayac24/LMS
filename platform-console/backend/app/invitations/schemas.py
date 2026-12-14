"""Request and response models for the public invitation endpoints."""

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, StringConstraints


class PreviewRequest(BaseModel):
    # Unknown fields are rejected: nothing the client sends can choose an email, role or scope.
    model_config = ConfigDict(extra="forbid")

    token: Annotated[str, StringConstraints(min_length=1, max_length=512)]


class AcceptRequest(PreviewRequest):
    full_name: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
    ]
    password: Annotated[str, StringConstraints(min_length=1, max_length=1024)]


class PreviewData(BaseModel):
    email: str
    scope: Literal["platform", "organization", "workspace"]
    expires_at: datetime
    # True when an existing tenant account should sign in and accept instead of choosing a password.
    account_exists: bool = False


class AcceptedData(BaseModel):
    status: Literal["accepted"] = "accepted"


class AcceptExistingRequest(PreviewRequest):
    """Signed-in accept: the token only. Who is accepting comes from the access token."""
