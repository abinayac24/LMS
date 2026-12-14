"""Dataset Setup models; mirror ``alembic/proposed/0020_dataset_setup.py`` (the migration is the
source of truth for constraints, RLS and grants)."""

import uuid
from datetime import datetime

from sqlalchemy import BigInteger, DateTime, Integer, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.modules.institution.models import ActorMixin, _tenant, _uuid

MODES = ("none", "default", "manual", "both")


class DatasetSetup(UUIDPrimaryKeyMixin, TimestampMixin, ActorMixin, Base):
    """What one institution chose for Courses and Coding. One row per tenant."""

    __tablename__ = "dataset_setups"

    tenant_id: Mapped[uuid.UUID] = _tenant()
    courses_mode: Mapped[str] = mapped_column(Text, nullable=False, server_default="none")
    coding_mode: Mapped[str] = mapped_column(Text, nullable=False, server_default="none")


class DatasetSetupItem(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """One default dataset in one institution. ``UNIQUE (tenant, domain, dataset_key)`` is the
    duplicate guard; the package itself is an ordinary ``content_imports`` row (``import_id``)."""

    __tablename__ = "dataset_setup_items"

    tenant_id: Mapped[uuid.UUID] = _tenant()
    domain: Mapped[str] = mapped_column(Text, nullable=False)
    dataset_key: Mapped[str] = mapped_column(Text, nullable=False)
    package_sha256: Mapped[str] = mapped_column(Text, nullable=False)
    import_id: Mapped[uuid.UUID | None] = _uuid(nullable=True)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="pending")
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    course_id: Mapped[uuid.UUID | None] = _uuid(nullable=True)
    error_code: Mapped[str | None] = mapped_column(Text)
    error_message: Mapped[str | None] = mapped_column(Text)
    requested_by: Mapped[uuid.UUID] = _uuid()


class DatasetSetupRun(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """One attempt (import, retry or update_copy) of a dataset in one institution; mirrors
    ``alembic/proposed/0021_dataset_setup_runs.py``. Append-and-update only."""

    __tablename__ = "dataset_setup_runs"

    tenant_id: Mapped[uuid.UUID] = _tenant()
    item_id: Mapped[uuid.UUID] = _uuid()
    domain: Mapped[str] = mapped_column(Text, nullable=False)
    dataset_key: Mapped[str] = mapped_column(Text, nullable=False)
    attempt: Mapped[int] = mapped_column(Integer, nullable=False)
    run_kind: Mapped[str] = mapped_column(Text, nullable=False, server_default="import")
    dataset_version: Mapped[str | None] = mapped_column(Text)
    package_sha256: Mapped[str] = mapped_column(Text, nullable=False)
    package_size_bytes: Mapped[int | None] = mapped_column(BigInteger)
    import_id: Mapped[uuid.UUID | None] = _uuid(nullable=True)
    course_id: Mapped[uuid.UUID | None] = _uuid(nullable=True)
    course_code_override: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="queued")
    error_code: Mapped[str | None] = mapped_column(Text)
    error_message: Mapped[str | None] = mapped_column(Text)
    requested_by: Mapped[uuid.UUID] = _uuid()
    queued_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
