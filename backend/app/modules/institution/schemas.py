import uuid
from datetime import date, datetime, time
from decimal import Decimal
from typing import Annotated, Any, ClassVar, Literal

from pydantic import AfterValidator, Field, StringConstraints, field_validator, model_validator

from app.core.schemas import CamelModel, StrictRequest
from app.modules.institution import validators as v

Code = Annotated[
    str, StringConstraints(min_length=1, max_length=32, pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")
]
Name = Annotated[str, StringConstraints(min_length=2, max_length=120)]
ShortText = Annotated[str, StringConstraints(max_length=300)]
Status = Literal["active", "inactive"]
DegreeLevel = Literal["certificate", "diploma", "undergraduate", "postgraduate", "doctorate"]
EventType = Literal[
    "holiday",
    "exam",
    "event",
    "deadline",
    "other",
    "registration",
    "orientation",
    "break",
    "meeting",
    "training",
]


class _Blankable(StrictRequest):
    """Forms send "" for an emptied optional field: treat it as null (cleared)."""

    @model_validator(mode="before")
    @classmethod
    def _blank_to_none(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        out = dict(data)
        for name, info in cls.model_fields.items():
            if info.is_required():
                continue
            for key in (name, info.alias):
                if key is not None and out.get(key) == "":
                    out[key] = None
        return out


class _Code(_Blankable):
    @field_validator("code", check_fields=False)
    @classmethod
    def _upper(cls, value: str | None) -> str | None:
        return value.upper() if value else value


class Audited(CamelModel):
    id: uuid.UUID
    status: str
    created_at: datetime
    updated_at: datetime


class _Patch(_Blankable):
    """PATCH body: sending ``null`` is allowed only for optional fields."""

    non_nullable: ClassVar[tuple[str, ...]] = ()
    # Optimistic concurrency: when sent, must equal the stored version (else 409).
    version: Annotated[int, Field(ge=1)] | None = None

    @model_validator(mode="after")
    def _no_null_required(self) -> "_Patch":
        for name in self.model_fields_set:
            if name in self.non_nullable and getattr(self, name) is None:
                raise ValueError(f"{name} cannot be empty")
        return self


Email = Annotated[str, AfterValidator(v.email_address)]
Phone = Annotated[str, AfterValidator(v.phone_number)]
Timezone = Annotated[str, AfterValidator(v.timezone_name)]
CountryCode = Annotated[str, AfterValidator(v.country_code)]
HttpsUrl = Annotated[str, AfterValidator(v.https_url)]
Line = Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)]
Region = Annotated[str, StringConstraints(strip_whitespace=True, max_length=100)]
Postal = Annotated[str, StringConstraints(strip_whitespace=True, max_length=30)]
CampusType = Literal["main", "branch", "satellite", "online", "other"]
InstitutionType = Literal["university", "college", "institute", "school", "other"]
Description = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)]


# ---------------------------------------------------------------- campus
class CampusCreate(_Code):
    code: Code
    name: Name
    campus_type: CampusType = "main"
    address: Line | None = None
    address_line_2: Line | None = None
    city: Region | None = None
    state_region: Region | None = None
    postal_code: Postal | None = None
    country_code: CountryCode | None = None
    timezone: Timezone | None = None  # defaults to the institution's timezone
    contact_email: Email | None = None
    contact_phone: Phone | None = None


class CampusUpdate(_Patch):
    non_nullable = ("name", "campus_type", "timezone")
    name: Name | None = None
    campus_type: CampusType | None = None
    address: Line | None = None
    address_line_2: Line | None = None
    city: Region | None = None
    state_region: Region | None = None
    postal_code: Postal | None = None
    country_code: CountryCode | None = None
    timezone: Timezone | None = None
    contact_email: Email | None = None
    contact_phone: Phone | None = None


class CampusOut(Audited):
    code: str
    name: str
    campus_type: str
    address: str | None = None
    address_line_2: str | None = None
    city: str | None = None
    state_region: str | None = None
    postal_code: str | None = None
    country_code: str | None = None
    timezone: str
    contact_email: str | None = None
    contact_phone: str | None = None
    is_primary: bool
    department_count: int = 0
    version: int


# ------------------------------------------------------------ department
class DepartmentCreate(_Code):
    campus_id: uuid.UUID
    parent_department_id: uuid.UUID | None = None
    code: Code
    name: Name
    description: Description | None = None
    contact_email: Email | None = None
    contact_phone: Phone | None = None


class DepartmentUpdate(_Patch):
    non_nullable = ("name",)
    name: Name | None = None
    parent_department_id: uuid.UUID | None = None
    description: Description | None = None
    contact_email: Email | None = None
    contact_phone: Phone | None = None


class DepartmentOut(Audited):
    campus_id: uuid.UUID
    campus_name: str | None = None
    parent_department_id: uuid.UUID | None = None
    parent_department_name: str | None = None
    code: str
    name: str
    description: str | None = None
    contact_email: str | None = None
    contact_phone: str | None = None
    program_count: int = 0
    version: int


# ----------------------------------------------------------- qualification
class QualificationCreate(_Code):
    code: Annotated[
        str, StringConstraints(min_length=2, max_length=32, pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")
    ]
    name: Annotated[str, StringConstraints(min_length=2, max_length=80)]
    level: DegreeLevel


class QualificationUpdate(_Patch):
    non_nullable = ("name", "level")
    name: Annotated[str, StringConstraints(min_length=2, max_length=80)] | None = None
    level: DegreeLevel | None = None


class QualificationOut(Audited):
    code: str
    name: str
    level: str
    version: int


# --------------------------------------------------------------- program
DeliveryMode = Literal["on_campus", "online", "hybrid"]
DurationUnit = Literal["years", "months", "semesters"]
DurationValue = Annotated[Decimal, Field(gt=0, le=100, max_digits=6, decimal_places=2)]
Semesters = Annotated[int, Field(ge=1, le=24)]


class _ProgramDates(_Blankable):
    @model_validator(mode="after")
    def _effective_range(self) -> "_ProgramDates":
        start = getattr(self, "effective_start_date", None)
        end = getattr(self, "effective_end_date", None)
        if start is not None and end is not None and end <= start:
            raise ValueError("Effective end date must be after the start date")
        return self


class ProgramCreate(_Code, _ProgramDates):
    department_id: uuid.UUID
    code: Code
    name: Name
    # Defaults to the generic qualification of ``degree_level`` when omitted (older clients).
    qualification_id: uuid.UUID | None = None
    degree_level: DegreeLevel | None = None  # derived from the qualification when omitted
    default_campus_id: uuid.UUID | None = None
    duration_value: DurationValue | None = None
    duration_unit: DurationUnit | None = None
    duration_semesters: Semesters = 8
    delivery_mode: DeliveryMode = "on_campus"
    description: Description | None = None
    effective_start_date: date | None = None
    effective_end_date: date | None = None
    # Initial campus availability; defaults to the department's campus (+ the default campus).
    campus_ids: Annotated[list[uuid.UUID], Field(max_length=50)] | None = None


class ProgramUpdate(_Patch, _ProgramDates):
    non_nullable = (
        "name",
        "qualification_id",
        "degree_level",
        "duration_semesters",
        "delivery_mode",
    )
    name: Name | None = None
    qualification_id: uuid.UUID | None = None
    degree_level: DegreeLevel | None = None
    default_campus_id: uuid.UUID | None = None
    duration_value: DurationValue | None = None
    duration_unit: DurationUnit | None = None
    duration_semesters: Semesters | None = None
    delivery_mode: DeliveryMode | None = None
    description: Description | None = None
    effective_start_date: date | None = None
    effective_end_date: date | None = None


class ProgramOut(Audited):
    department_id: uuid.UUID
    department_name: str | None = None
    campus_id: uuid.UUID | None = None  # the department's campus
    campus_name: str | None = None
    qualification_id: uuid.UUID
    qualification_name: str | None = None
    default_campus_id: uuid.UUID | None = None
    code: str
    name: str
    degree_level: str
    duration_value: float | None = None
    duration_unit: str | None = None
    duration_semesters: int
    delivery_mode: str
    description: str | None = None
    effective_start_date: date | None = None
    effective_end_date: date | None = None
    campus_count: int = 0
    campus_names: str | None = None
    version: int


class ProgramCampusOut(CamelModel):
    campus_id: uuid.UUID
    campus_code: str
    campus_name: str
    is_default: bool
    status: str


class ProgramCampusesUpdate(StrictRequest):
    """Replace the set of campuses where the program is offered."""

    campus_ids: Annotated[list[uuid.UUID], Field(min_length=1, max_length=50)]
    default_campus_id: uuid.UUID | None = None


# ---------------------------------------------------------- academic year
LifecycleStatus = Literal["draft", "scheduled", "active", "closed"]


class _DateRange(_Code):
    """End must be after start (academic years, semesters)."""

    allow_same_day: ClassVar[bool] = False

    @model_validator(mode="after")
    def _ordered(self) -> "_DateRange":
        start, end = getattr(self, "start_date", None), getattr(self, "end_date", None)
        if start is not None and end is not None:
            if end < start or (end == start and not self.allow_same_day):
                raise ValueError(
                    "End date must be after the start date"
                    if not self.allow_same_day
                    else "End date cannot be before the start date"
                )
        return self


class _DayRange(_DateRange):
    """Events may last a single day (end == start)."""

    allow_same_day: ClassVar[bool] = True


class AcademicYearCreate(_DateRange):
    label: Annotated[str, StringConstraints(min_length=2, max_length=100)]
    code: (
        Annotated[
            str,
            StringConstraints(min_length=2, max_length=50, pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]*$"),
        ]
        | None
    ) = None
    start_date: date
    end_date: date
    status: Literal["draft", "scheduled", "active"] = "draft"


class AcademicYearUpdate(_DateRange, _Patch):
    non_nullable = ("label", "start_date", "end_date")
    label: Annotated[str, StringConstraints(min_length=2, max_length=100)] | None = None
    start_date: date | None = None
    end_date: date | None = None


class AcademicYearOut(Audited):
    code: str
    label: str
    start_date: date
    end_date: date
    is_current: bool
    semester_count: int = 0
    version: int


class TransitionRequest(StrictRequest):
    """Optional reason; required when reopening a closed record."""

    reason: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] | None = None


# -------------------------------------------------------------- semester
class _Windows(_DateRange):
    @model_validator(mode="after")
    def _windows(self) -> "_Windows":
        for prefix, label in (("registration", "Registration"), ("examination", "Examination")):
            start = getattr(self, f"{prefix}_start_date", None)
            end = getattr(self, f"{prefix}_end_date", None)
            if start is not None and end is not None and end < start:
                raise ValueError(f"{label} end date cannot be before its start date")
        return self


SemesterCode = Annotated[
    str, StringConstraints(min_length=1, max_length=50, pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")
]


class SemesterCreate(_Windows):
    academic_year_id: uuid.UUID
    number: Annotated[int, Field(ge=1, le=24)]
    code: SemesterCode | None = None  # defaults to S<number>
    name: Name
    start_date: date
    end_date: date
    registration_start_date: date | None = None
    registration_end_date: date | None = None
    examination_start_date: date | None = None
    examination_end_date: date | None = None


class SemesterUpdate(_Windows, _Patch):
    non_nullable = ("name", "start_date", "end_date")
    name: Name | None = None
    start_date: date | None = None
    end_date: date | None = None
    registration_start_date: date | None = None
    registration_end_date: date | None = None
    examination_start_date: date | None = None
    examination_end_date: date | None = None
    # Required when students are already enrolled in the semester and its dates change.
    confirm_impact: bool = False


class SemesterOut(Audited):
    academic_year_id: uuid.UUID
    academic_year_label: str | None = None
    code: str
    number: int
    name: str
    start_date: date
    end_date: date
    registration_start_date: date | None = None
    registration_end_date: date | None = None
    examination_start_date: date | None = None
    examination_end_date: date | None = None
    version: int


# ----------------------------------------------------------------- batch
BatchCode = Annotated[
    str, StringConstraints(min_length=2, max_length=50, pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")
]
BatchName = Annotated[str, StringConstraints(min_length=1, max_length=80)]
CohortYear = Annotated[int, Field(ge=1900, le=2300)]


class _BatchWindow(_Blankable):
    """Year / date ordering shared by batch create and update (the DB repeats these checks)."""

    @field_validator("batch_code", check_fields=False)
    @classmethod
    def _upper_code(cls, value: str | None) -> str | None:
        return value.upper() if value else value

    @model_validator(mode="after")
    def _ordered(self) -> "_BatchWindow":
        admission = getattr(self, "admission_year", None)
        graduation = getattr(self, "expected_graduation_year", None)
        if admission is not None and graduation is not None and graduation < admission:
            raise ValueError("Expected graduation year cannot be before the admission year")
        start, end = getattr(self, "start_date", None), getattr(self, "expected_end_date", None)
        if start is not None and end is not None and end <= start:
            raise ValueError("Expected end date must be after the start date")
        return self


class BatchCreate(_BatchWindow):
    program_id: uuid.UUID
    # Defaults to the program's default campus; the program must be offered at the campus.
    campus_id: uuid.UUID | None = None
    academic_year_id: uuid.UUID | None = None
    name: BatchName
    batch_code: BatchCode | None = None  # defaults to <program code>-<name>
    admission_year: CohortYear | None = None  # defaults to the academic year's starting year
    expected_graduation_year: CohortYear | None = None
    start_date: date | None = None
    expected_end_date: date | None = None


class BatchUpdate(_BatchWindow, _Patch):
    """Program, campus and academic year are fixed once a batch exists."""

    non_nullable = ("name", "batch_code")
    name: BatchName | None = None
    batch_code: BatchCode | None = None
    admission_year: CohortYear | None = None
    expected_graduation_year: CohortYear | None = None
    start_date: date | None = None
    expected_end_date: date | None = None


class BatchOut(Audited):
    program_id: uuid.UUID
    program_name: str | None = None
    program_code: str | None = None
    department_id: uuid.UUID | None = None
    department_name: str | None = None
    campus_id: uuid.UUID
    campus_name: str | None = None
    academic_year_id: uuid.UUID | None = None
    academic_year_label: str | None = None
    batch_code: str
    name: str
    admission_year: int | None = None
    expected_graduation_year: int | None = None
    start_date: date | None = None
    expected_end_date: date | None = None
    section_count: int = 0
    student_count: int = 0
    version: int


# --------------------------------------------------------------- section
SectionName = Annotated[str, StringConstraints(min_length=1, max_length=40)]
SectionCode = Annotated[
    str, StringConstraints(min_length=1, max_length=32, pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")
]
Capacity = Annotated[int, Field(ge=1, le=1000)]


class _SectionCode(_Blankable):
    @field_validator("code", check_fields=False)
    @classmethod
    def _upper_code(cls, value: str | None) -> str | None:
        return value.upper() if value else value


class SectionCreate(_SectionCode):
    batch_id: uuid.UUID
    name: SectionName
    code: SectionCode | None = None  # defaults to the name
    capacity: Capacity | None = None


class SectionUpdate(_SectionCode, _Patch):
    non_nullable = ("name", "code")
    name: SectionName | None = None
    code: SectionCode | None = None
    capacity: Capacity | None = None


class SectionOut(Audited):
    batch_id: uuid.UUID
    batch_name: str | None = None
    batch_code: str | None = None
    program_id: uuid.UUID | None = None
    program_name: str | None = None
    campus_id: uuid.UUID | None = None
    campus_name: str | None = None
    code: str
    name: str
    capacity: int | None = None
    student_count: int = 0
    version: int


# -------------------------------------------------------------- calendar
Visibility = Literal["all", "staff", "students"]
EventTitle = Annotated[str, StringConstraints(min_length=2, max_length=160)]
EventText = Annotated[str, StringConstraints(max_length=2000)]


class CalendarEventCreate(_DayRange):
    """An event is all-day (no times) or timed (start and end time, in ``timezone``)."""

    @model_validator(mode="after")
    def _times(self) -> "CalendarEventCreate":
        if (self.start_time is None) != (self.end_time is None):
            raise ValueError("Enter both the start time and the end time, or neither")
        return self

    title: EventTitle
    event_type: EventType = "event"
    description: EventText | None = None
    start_date: date
    end_date: date
    # Both times given = a timed event; none = an all-day event.
    start_time: time | None = None
    end_time: time | None = None
    timezone: Timezone | None = None  # timed events only; defaults to the institution's
    visibility: Visibility | None = None  # defaults to the institution's setting
    campus_id: uuid.UUID | None = None
    department_id: uuid.UUID | None = None


class CalendarEventUpdate(_DayRange, _Patch):
    # start/end time pairing is checked on the merged record (calendar.validate_event)
    non_nullable = ("title", "event_type", "start_date", "end_date", "visibility")
    title: EventTitle | None = None
    event_type: EventType | None = None
    description: EventText | None = None
    start_date: date | None = None
    end_date: date | None = None
    start_time: time | None = None
    end_time: time | None = None
    timezone: Timezone | None = None
    visibility: Visibility | None = None


class CalendarEventOut(Audited):
    title: str
    event_type: str
    description: str | None = None
    start_date: date
    end_date: date
    is_all_day: bool
    start_time: time | None = None
    end_time: time | None = None
    timezone: str | None = None
    visibility: str
    campus_id: uuid.UUID | None = None
    campus_name: str | None = None
    department_id: uuid.UUID | None = None
    department_name: str | None = None
    version: int


# --------------------------------------------------------------- profile
class Accreditation(StrictRequest):
    body: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
    identifier: Annotated[str, StringConstraints(strip_whitespace=True, max_length=80)] | None = (
        None
    )
    valid_until: date | None = None


class AccreditationOut(CamelModel):
    body: str
    identifier: str | None = None
    valid_until: date | None = None


class InstitutionProfileUpdate(_Patch):
    non_nullable = ("name", "institution_code", "institution_type", "timezone")
    name: Name | None = None
    institution_code: (
        Annotated[
            str,
            StringConstraints(min_length=2, max_length=50, pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]*$"),
        ]
        | None
    ) = None
    legal_name: Annotated[str, StringConstraints(strip_whitespace=True, max_length=250)] | None = (
        None
    )
    institution_type: InstitutionType | None = None
    timezone: Timezone | None = None
    locale: Annotated[str, AfterValidator(v.locale_tag)] | None = None
    description: Description | None = None
    website: HttpsUrl | None = None
    email: Email | None = None
    phone: Phone | None = None
    address_line_1: Line | None = None
    address_line_2: Line | None = None
    city: Region | None = None
    state_region: Region | None = None
    postal_code: Postal | None = None
    country_code: CountryCode | None = None
    accreditations: Annotated[list[Accreditation], Field(max_length=20)] | None = None
    primary_color: Annotated[str, StringConstraints(pattern=r"^#[0-9A-Fa-f]{6}$")] | None = None
    logo_url: Annotated[str, StringConstraints(max_length=500)] | None = None

    @field_validator("institution_code")
    @classmethod
    def _code_upper(cls, value: str | None) -> str | None:
        return value.upper() if value else value


class InstitutionProfileOut(CamelModel):
    slug: str  # platform-owned tenant identifier: read-only
    institution_code: str
    name: str
    legal_name: str | None = None
    institution_type: str
    status: str
    timezone: str
    locale: str | None = None
    description: str | None = None
    website: str | None = None
    email: str | None = None
    phone: str | None = None
    address_line_1: str | None = None
    address_line_2: str | None = None
    city: str | None = None
    state_region: str | None = None
    postal_code: str | None = None
    country_code: str | None = None
    accreditations: list[AccreditationOut] = []
    primary_color: str | None = None
    logo_url: str | None = None
    version: int
    updated_at: datetime
