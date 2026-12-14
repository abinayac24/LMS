"""Moodle backup submission model; mirrors ``alembic/proposed/0024_moodle_submissions.py`` (the migration is the
source of truth for constraints, RLS and grants)."""

import uuid
from typing import Any

from sqlalchemy import BigInteger, Integer, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.modules.institution.models import _tenant, _uuid

STATUSES = (
    "uploading",
    "uploaded",
    "scanning",
    "scan_failed",
    "converting",
    "conversion_failed",
    "validating",
    "validation_failed",
    "awaiting_platform_review",
    "importing",
    "imported",
    "import_failed",
    "failed",
)
FAILED_STATUSES = ("scan_failed", "conversion_failed", "validation_failed", "failed")
RUNNING_STATUSES = ("scanning", "converting", "validating", "importing")


class MoodleSubmission(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """One uploaded ``.mbz`` of one institution and the evidence of every pipeline step."""

    __tablename__ = "moodle_submissions"

    tenant_id: Mapped[uuid.UUID] = _tenant()
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="uploading")
    original_filename: Mapped[str] = mapped_column(Text, nullable=False)
    size_bytes: Mapped[int | None] = mapped_column(BigInteger)
    sha256: Mapped[str | None] = mapped_column(Text)
    original_storage_key: Mapped[str] = mapped_column(Text, nullable=False)
    original_state: Mapped[str] = mapped_column(
        Text, nullable=False, server_default="quarantined_pending_d6"
    )
    package_storage_key: Mapped[str | None] = mapped_column(Text)
    package_sha256: Mapped[str | None] = mapped_column(Text)
    package_size_bytes: Mapped[int | None] = mapped_column(BigInteger)
    dataset_key: Mapped[str | None] = mapped_column(Text)
    rights_claim: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    scan: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    conversion: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    validation: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    error_code: Mapped[str | None] = mapped_column(Text)
    error_message: Mapped[str | None] = mapped_column(Text)
    attempt: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    review: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    import_id: Mapped[uuid.UUID | None] = _uuid(nullable=True)
    course_id: Mapped[uuid.UUID | None] = _uuid(nullable=True)
    import_attempt: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    import_error_code: Mapped[str | None] = mapped_column(Text)
    import_error_message: Mapped[str | None] = mapped_column(Text)
    created_by: Mapped[uuid.UUID] = _uuid()
    updated_by: Mapped[uuid.UUID | None] = _uuid(nullable=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, server_default="1")
