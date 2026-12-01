"""Institution hierarchy models (mirror ``alembic/versions/0002_institution_people.py``).

Campus -> Department -> Program -> Batch -> Section, plus Academic Year -> Semester and the
academic calendar. Every table is tenant-scoped (forced RLS) with composite foreign keys.
"""

import uuid
from datetime import date, time
from decimal import Decimal
from typing import Any

from sqlalchemy import Boolean, Date, ForeignKey, Integer, Numeric, Text, Time, text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


def _tenant() -> Mapped[uuid.UUID]:
    return mapped_column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False)


def _uuid(nullable: bool = False) -> Mapped[uuid.UUID]:
    return mapped_column(UUID(as_uuid=True), nullable=nullable)


class ActorMixin:
    """Who created/last changed a row, and an optimistic-concurrency counter."""

    created_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    updated_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    version: Mapped[int] = mapped_column(Integer, nullable=False, server_default="1")


class Institution(UUIDPrimaryKeyMixin, TimestampMixin, ActorMixin, Base):
    """The institution's own profile; exactly one per tenant (tenant = platform identity)."""

    __tablename__ = "institutions"
    tenant_id: Mapped[uuid.UUID] = _tenant()
    institution_code: Mapped[str] = mapped_column(Text, nullable=False)
    display_name: Mapped[str] = mapped_column(Text, nullable=False)
    legal_name: Mapped[str | None] = mapped_column(Text)
    institution_type: Mapped[str] = mapped_column(Text, nullable=False, server_default="university")
    website_url: Mapped[str | None] = mapped_column(Text)
    primary_email: Mapped[str | None] = mapped_column(Text)
    primary_phone: Mapped[str | None] = mapped_column(Text)
    address_line_1: Mapped[str | None] = mapped_column(Text)
    address_line_2: Mapped[str | None] = mapped_column(Text)
    city: Mapped[str | None] = mapped_column(Text)
    state_region: Mapped[str | None] = mapped_column(Text)
    postal_code: Mapped[str | None] = mapped_column(Text)
    country_code: Mapped[str | None] = mapped_column(Text)
    timezone: Mapped[str] = mapped_column(Text, nullable=False)
    locale: Mapped[str | None] = mapped_column(Text)
    logo_object_key: Mapped[str | None] = mapped_column(Text)  # reserved: upload not built yet
    description: Mapped[str | None] = mapped_column(Text)
    accreditations: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="active")


class Campus(UUIDPrimaryKeyMixin, TimestampMixin, ActorMixin, Base):
    __tablename__ = "campuses"
    tenant_id: Mapped[uuid.UUID] = _tenant()
    institution_id: Mapped[uuid.UUID] = _uuid()
    code: Mapped[str] = mapped_column(Text, nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    campus_type: Mapped[str] = mapped_column(Text, nullable=False, server_default="main")
    address: Mapped[str | None] = mapped_column(Text)  # address line 1
    address_line_2: Mapped[str | None] = mapped_column(Text)
    city: Mapped[str | None] = mapped_column(Text)
    state_region: Mapped[str | None] = mapped_column(Text)
    postal_code: Mapped[str | None] = mapped_column(Text)
    country_code: Mapped[str | None] = mapped_column(Text)
    timezone: Mapped[str] = mapped_column(Text, nullable=False)
    contact_email: Mapped[str | None] = mapped_column(Text)
    contact_phone: Mapped[str | None] = mapped_column(Text)
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="active")


class Department(UUIDPrimaryKeyMixin, TimestampMixin, ActorMixin, Base):
    __tablename__ = "departments"
    tenant_id: Mapped[uuid.UUID] = _tenant()
    campus_id: Mapped[uuid.UUID] = _uuid()
    parent_department_id: Mapped[uuid.UUID | None] = _uuid(True)
    code: Mapped[str] = mapped_column(Text, nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    contact_email: Mapped[str | None] = mapped_column(Text)
    contact_phone: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="active")


class Qualification(UUIDPrimaryKeyMixin, TimestampMixin, ActorMixin, Base):
    """Institution-managed catalogue of awards (B.Tech, MBA, ...), seeded with defaults."""

    __tablename__ = "qualifications"
    tenant_id: Mapped[uuid.UUID] = _tenant()
    code: Mapped[str] = mapped_column(Text, nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    level: Mapped[str] = mapped_column(Text, nullable=False)
    is_default: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="active")


class Program(UUIDPrimaryKeyMixin, TimestampMixin, ActorMixin, Base):
    __tablename__ = "programs"
    tenant_id: Mapped[uuid.UUID] = _tenant()
    department_id: Mapped[uuid.UUID] = _uuid()
    qualification_id: Mapped[uuid.UUID] = _uuid()
    default_campus_id: Mapped[uuid.UUID | None] = _uuid(True)
    code: Mapped[str] = mapped_column(Text, nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    degree_level: Mapped[str] = mapped_column(Text, nullable=False, server_default="undergraduate")
    duration_value: Mapped[Decimal | None] = mapped_column(Numeric(6, 2))
    duration_unit: Mapped[str | None] = mapped_column(Text)
    duration_semesters: Mapped[int] = mapped_column(Integer, nullable=False, server_default="8")
    delivery_mode: Mapped[str] = mapped_column(Text, nullable=False, server_default="on_campus")
    description: Mapped[str | None] = mapped_column(Text)
    effective_start_date: Mapped[date | None] = mapped_column(Date)
    effective_end_date: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="active")


class ProgramCampus(TimestampMixin, Base):
    """A program offered at a campus (status flips instead of deleting rows)."""

    __tablename__ = "program_campuses"
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tenants.id"), primary_key=True
    )
    program_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    campus_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="active")
    created_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))


class AcademicYear(UUIDPrimaryKeyMixin, TimestampMixin, ActorMixin, Base):
    __tablename__ = "academic_years"
    tenant_id: Mapped[uuid.UUID] = _tenant()
    institution_id: Mapped[uuid.UUID] = _uuid()
    code: Mapped[str] = mapped_column(Text, nullable=False)
    label: Mapped[str] = mapped_column(Text, nullable=False)  # the year's display name
    # Overlap and "one current year" are scoped per calendar. Only 'default' exists until the
    # institution-level parallel-calendar setting is built; until then overlaps are rejected.
    calendar_key: Mapped[str] = mapped_column(Text, nullable=False, server_default="default")
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    is_current: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="draft")


class Semester(UUIDPrimaryKeyMixin, TimestampMixin, ActorMixin, Base):
    __tablename__ = "semesters"
    tenant_id: Mapped[uuid.UUID] = _tenant()
    academic_year_id: Mapped[uuid.UUID] = _uuid()
    code: Mapped[str] = mapped_column(Text, nullable=False)
    number: Mapped[int] = mapped_column(Integer, nullable=False)  # sequence number in the year
    name: Mapped[str] = mapped_column(Text, nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    registration_start_date: Mapped[date | None] = mapped_column(Date)
    registration_end_date: Mapped[date | None] = mapped_column(Date)
    examination_start_date: Mapped[date | None] = mapped_column(Date)
    examination_end_date: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="draft")


class Batch(UUIDPrimaryKeyMixin, TimestampMixin, ActorMixin, Base):
    """A cohort admitted to a program at a campus. Status is ``active`` / ``closed``."""

    __tablename__ = "batches"
    tenant_id: Mapped[uuid.UUID] = _tenant()
    program_id: Mapped[uuid.UUID] = _uuid()
    campus_id: Mapped[uuid.UUID] = _uuid()
    academic_year_id: Mapped[uuid.UUID | None] = _uuid(True)
    batch_code: Mapped[str] = mapped_column(Text, nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    admission_year: Mapped[int | None] = mapped_column(Integer)
    expected_graduation_year: Mapped[int | None] = mapped_column(Integer)
    start_date: Mapped[date | None] = mapped_column(Date)
    expected_end_date: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="active")


class Section(UUIDPrimaryKeyMixin, TimestampMixin, ActorMixin, Base):
    __tablename__ = "sections"
    tenant_id: Mapped[uuid.UUID] = _tenant()
    batch_id: Mapped[uuid.UUID] = _uuid()
    code: Mapped[str] = mapped_column(Text, nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    capacity: Mapped[int | None] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="active")


class CalendarEvent(UUIDPrimaryKeyMixin, TimestampMixin, ActorMixin, Base):
    """An event spanning ``start_date``..``end_date``; timed only when it has both times."""

    __tablename__ = "calendar_events"
    tenant_id: Mapped[uuid.UUID] = _tenant()
    title: Mapped[str] = mapped_column(Text, nullable=False)
    event_type: Mapped[str] = mapped_column(Text, nullable=False, server_default="event")
    description: Mapped[str | None] = mapped_column(Text)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    is_all_day: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))
    start_time: Mapped[time | None] = mapped_column(Time)
    end_time: Mapped[time | None] = mapped_column(Time)
    timezone: Mapped[str | None] = mapped_column(Text)
    visibility: Mapped[str] = mapped_column(Text, nullable=False, server_default="all")
    campus_id: Mapped[uuid.UUID | None] = _uuid(True)
    department_id: Mapped[uuid.UUID | None] = _uuid(True)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="active")


class InstitutionSetting(TimestampMixin, Base):
    """An override of a registered setting (keys and defaults live in ``settings.py``)."""

    __tablename__ = "institution_settings"
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tenants.id"), primary_key=True
    )
    key: Mapped[str] = mapped_column(Text, primary_key=True)
    value: Mapped[Any] = mapped_column(JSONB, nullable=False)
    created_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    updated_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    version: Mapped[int] = mapped_column(Integer, nullable=False, server_default="1")
