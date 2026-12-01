"""Pydantic schemas for the LMS module."""

import uuid
from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import Field, StringConstraints, field_validator, model_validator

from app.core.schemas import CamelModel, StrictRequest
from app.modules.lms.content_rules import MAX_RESOURCES, clean_http_url, clean_markdown


class CategoryCreate(StrictRequest):
    name: str = Field(min_length=1, max_length=120)
    code: str = Field(min_length=1, max_length=32)
    description: str | None = Field(default=None, max_length=2000)
    parent_id: uuid.UUID | None = None


class CategoryUpdate(StrictRequest):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    code: str | None = Field(default=None, min_length=1, max_length=32)
    description: str | None = Field(default=None, max_length=2000)
    parent_id: uuid.UUID | None = None
    version: int


class CategoryOut(CamelModel):
    id: uuid.UUID
    name: str
    code: str
    description: str | None = None
    parent_id: uuid.UUID | None = None
    parent_name: str | None = None
    course_count: int = 0
    version: int
    created_at: datetime
    updated_at: datetime


class InstructorSummaryOut(CamelModel):
    user_id: uuid.UUID
    full_name: str
    email: str
    is_primary: bool = False


class CourseCreate(StrictRequest):
    title: str = Field(min_length=1, max_length=200)
    code: str = Field(min_length=1, max_length=50)
    summary: str | None = Field(default=None, max_length=500)
    description: str | None = Field(default=None, max_length=10000)
    category_id: uuid.UUID | None = None
    department_id: uuid.UUID | None = None
    campus_id: uuid.UUID | None = None
    learning_objectives: list[str] = Field(default_factory=list)
    duration: str | None = Field(default=None, max_length=64)
    thumbnail_url: str | None = Field(default=None, max_length=1000)
    status: str = Field(default="draft")


class CourseUpdate(StrictRequest):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    code: str | None = Field(default=None, min_length=1, max_length=50)
    summary: str | None = Field(default=None, max_length=500)
    description: str | None = Field(default=None, max_length=10000)
    category_id: uuid.UUID | None = None
    department_id: uuid.UUID | None = None
    campus_id: uuid.UUID | None = None
    learning_objectives: list[str] | None = None
    duration: str | None = Field(default=None, max_length=64)
    thumbnail_url: str | None = Field(default=None, max_length=1000)
    status: str | None = None
    version: int


class CourseDuplicateIn(StrictRequest):
    new_title: str | None = Field(default=None, max_length=200)
    new_code: str | None = Field(default=None, max_length=50)


class CourseOut(CamelModel):
    id: uuid.UUID
    title: str
    code: str
    summary: str | None = None
    description: str | None = None
    category_id: uuid.UUID | None = None
    category_name: str | None = None
    department_id: uuid.UUID | None = None
    department_name: str | None = None
    campus_id: uuid.UUID | None = None
    campus_name: str | None = None
    learning_objectives: list[str] = Field(default_factory=list)
    duration: str | None = None
    thumbnail_url: str | None = None
    status: str
    instructor_count: int = 0
    instructors: list[InstructorSummaryOut] = Field(default_factory=list)
    assigned_sections: list[str] = Field(default_factory=list)
    assigned_batches: list[str] = Field(default_factory=list)
    version: int
    created_at: datetime
    updated_at: datetime


class InstructorAssignIn(StrictRequest):
    user_id: uuid.UUID
    is_primary: bool = False


class InstructorOut(CamelModel):
    id: uuid.UUID
    course_id: uuid.UUID
    user_id: uuid.UUID
    full_name: str
    email: str
    department_name: str | None = None
    is_primary: bool
    assigned_at: datetime


class DependentsOut(CamelModel):
    can_delete: bool
    blockers: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


# ----------------------------------------------------------------------------- Sprint 1B
# Course structure and lesson authoring.

LessonType = Literal["text", "document", "video", "link"]
ResourceKind = Literal["file", "link"]
# Markdown keeps its whitespace exactly as typed (indented code blocks, trailing newlines).
MarkdownText = Annotated[str, StringConstraints(strip_whitespace=False)]


class ModuleCreate(StrictRequest):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)


class ModuleUpdate(StrictRequest):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    is_published: bool | None = None
    version: int


class SectionCreate(StrictRequest):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)


class SectionUpdate(StrictRequest):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    is_published: bool | None = None
    version: int


class LessonCreate(StrictRequest):
    module_id: uuid.UUID
    section_id: uuid.UUID | None = None
    title: str = Field(min_length=1, max_length=200)
    lesson_type: LessonType


class LessonUpdate(StrictRequest):
    is_required: bool | None = None
    is_published: bool | None = None
    version: int


class ResourceIn(StrictRequest):
    kind: ResourceKind
    url: str | None = None
    file_id: uuid.UUID | None = None
    title: str = Field(min_length=1, max_length=200)
    is_primary: bool = False
    is_downloadable: bool = False

    @field_validator("url")
    @classmethod
    def _url(cls, value: str | None) -> str | None:
        return None if value is None else clean_http_url(value)

    @model_validator(mode="after")
    def _target(self) -> "ResourceIn":
        if self.kind == "link" and (self.url is None or self.file_id is not None):
            raise ValueError("A link resource needs a url and no fileId")
        if self.kind == "file" and (self.file_id is None or self.url is not None):
            raise ValueError("A file resource needs a fileId and no url")
        return self


class DraftIn(StrictRequest):
    title: str = Field(min_length=1, max_length=200)
    lesson_type: LessonType
    body_markdown: MarkdownText = ""
    duration_minutes: int | None = Field(default=None, ge=0, le=100_000)
    resources: list[ResourceIn] = Field(default_factory=list, max_length=MAX_RESOURCES)
    # Required when a draft already exists (its current version); omitted for the first draft save.
    version: int | None = None

    @field_validator("body_markdown")
    @classmethod
    def _body(cls, value: str) -> str:
        return clean_markdown(value)

    @model_validator(mode="after")
    def _one_primary(self) -> "DraftIn":
        if sum(1 for r in self.resources if r.is_primary) > 1:
            raise ValueError("Only one resource can be primary")
        return self


class PublishIn(StrictRequest):
    change_note: str | None = Field(default=None, max_length=500)
    version: int  # the draft's version: publishing stale content is refused


class RestoreIn(StrictRequest):
    replace_draft: bool = False


class OrderLesson(StrictRequest):
    id: uuid.UUID


class OrderSection(StrictRequest):
    id: uuid.UUID
    lesson_ids: list[uuid.UUID] = Field(default_factory=list)


class OrderModule(StrictRequest):
    id: uuid.UUID
    lesson_ids: list[uuid.UUID] = Field(default_factory=list)  # loose lessons (listed first)
    sections: list[OrderSection] = Field(default_factory=list)


class OrderIn(StrictRequest):
    modules: list[OrderModule]


class ResourceOut(CamelModel):
    id: uuid.UUID
    kind: str
    url: str | None = None
    file_id: uuid.UUID | None = None
    title: str
    is_primary: bool
    is_downloadable: bool
    position: int
    # filled for kind = file (Sprint 1C)
    file_name: str | None = None
    file_category: str | None = None
    file_content_type: str | None = None
    file_size_bytes: int | None = None
    file_status: str | None = None


class RevisionSummaryOut(CamelModel):
    id: uuid.UUID
    revision_number: int
    state: str
    title: str
    lesson_type: str
    change_note: str | None = None
    restored_from_revision_id: uuid.UUID | None = None
    created_by: uuid.UUID | None = None
    created_by_name: str | None = None
    created_at: datetime
    published_at: datetime | None = None
    published_by: uuid.UUID | None = None
    published_by_name: str | None = None
    version: int


class RevisionOut(RevisionSummaryOut):
    body_markdown: str
    duration_minutes: int | None = None
    resources: list[ResourceOut] = Field(default_factory=list)


class ModuleOut(CamelModel):
    id: uuid.UUID
    course_id: uuid.UUID
    title: str
    description: str | None = None
    position: int
    is_published: bool
    version: int
    created_at: datetime
    updated_at: datetime


class SectionOut(CamelModel):
    id: uuid.UUID
    course_id: uuid.UUID
    module_id: uuid.UUID
    title: str
    description: str | None = None
    position: int
    is_published: bool
    version: int
    created_at: datetime
    updated_at: datetime


class LessonOut(CamelModel):
    id: uuid.UUID
    course_id: uuid.UUID
    module_id: uuid.UUID
    section_id: uuid.UUID | None = None
    position: int
    is_published: bool
    is_required: bool
    has_draft: bool
    has_published: bool
    state: str  # draft | published | published_with_draft | hidden
    version: int
    draft: RevisionOut | None = None
    published: RevisionOut | None = None
    created_at: datetime
    updated_at: datetime


class OutlineLessonOut(CamelModel):
    id: uuid.UUID
    title: str
    lesson_type: str
    position: int
    is_published: bool
    is_required: bool
    has_draft: bool
    has_published: bool
    state: str
    version: int


class OutlineSectionOut(CamelModel):
    id: uuid.UUID
    title: str
    position: int
    is_published: bool
    version: int
    lessons: list[OutlineLessonOut] = Field(default_factory=list)


class OutlineModuleOut(CamelModel):
    id: uuid.UUID
    title: str
    position: int
    is_published: bool
    version: int
    lessons: list[OutlineLessonOut] = Field(default_factory=list)  # loose lessons
    sections: list[OutlineSectionOut] = Field(default_factory=list)


class OutlineOut(CamelModel):
    course_id: uuid.UUID
    course_title: str
    course_code: str
    course_status: str
    modules: list[OutlineModuleOut] = Field(default_factory=list)


class ImpactOut(CamelModel):
    can_delete: bool
    requires_publish_permission: bool = False
    module_count: int = 0
    section_count: int = 0
    lesson_count: int = 0
    published_lesson_count: int = 0
    blockers: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


# ----------------------------------------------------------------------------- Sprint 1C
# Learning resource files and the guarded student view.


class FileDeclareIn(StrictRequest):
    filename: str = Field(min_length=1, max_length=255)
    size_bytes: int = Field(gt=0)


class FileAccessIn(StrictRequest):
    purpose: Literal["view", "download", "preview"] = "view"


class FileOut(CamelModel):
    id: uuid.UUID
    course_id: uuid.UUID
    filename: str
    extension: str
    category: str
    content_type: str
    status: str
    declared_size_bytes: int
    size_bytes: int | None = None
    sha256: str | None = None
    part_size_bytes: int
    part_count: int
    received_parts: list[int] = Field(default_factory=list)
    in_use: bool = False
    inline: bool = False
    created_by_name: str | None = None
    created_at: datetime
    completed_at: datetime | None = None


class PartOut(CamelModel):
    part_number: int
    size_bytes: int
    sha256: str
    received_parts: int


class FileAccessOut(CamelModel):
    url: str
    expires_at: datetime
    purpose: str
    inline: bool
    content_type: str
    filename: str
    size_bytes: int | None = None


class LearnLessonOut(CamelModel):
    """What a learner receives: the PUBLISHED revision only, never a draft."""

    id: uuid.UUID
    course_id: uuid.UUID
    title: str
    lesson_type: str
    body_markdown: str
    duration_minutes: int | None = None
    is_required: bool
    completed: bool = False
    resources: list[ResourceOut] = Field(default_factory=list)


# ----------------------------------------------------------------------------- Sprint 1D
class AssignmentIn(StrictRequest):
    """The complete desired set of audiences for a course (replaces the current set)."""

    batch_ids: list[uuid.UUID] = Field(default_factory=list, max_length=200)
    section_ids: list[uuid.UUID] = Field(default_factory=list, max_length=500)


class AssignmentOut(CamelModel):
    batch_ids: list[uuid.UUID]
    section_ids: list[uuid.UUID]
    batches: list[dict[str, str]] = Field(default_factory=list)
    sections: list[dict[str, str]] = Field(default_factory=list)


class LearnCourseOut(CamelModel):
    id: uuid.UUID
    code: str
    title: str
    summary: str | None = None
    description: str | None = None
    category_name: str | None = None
    thumbnail_url: str | None = None
    duration: str | None = None
    instructors: list[str] = Field(default_factory=list)
    total_lessons: int
    completed_lessons: int
    progress_percent: int
    next_lesson_id: uuid.UUID | None = None  # resume target; None once the course is completed
    last_lesson_id: uuid.UUID | None = None  # most recently opened lesson still visible to me
    last_accessed_at: datetime | None = None
    started: bool
    status: Literal["not_started", "in_progress", "completed"] = "not_started"
    completed_at: datetime | None = None


class LearnLessonItem(CamelModel):
    id: uuid.UUID
    title: str
    lesson_type: str
    duration_minutes: int | None = None
    is_required: bool
    completed: bool


class LessonCounts(CamelModel):
    """Required lessons only: optional lessons never change these numbers."""

    completed_lessons: int = 0
    total_lessons: int = 0
    progress_percent: int = 0


class LearnSectionItem(LessonCounts):
    id: uuid.UUID
    title: str
    description: str | None = None
    lessons: list[LearnLessonItem]


class LearnModuleItem(LessonCounts):
    id: uuid.UUID
    title: str
    description: str | None = None
    lessons: list[LearnLessonItem]  # loose lessons, listed before the sections
    sections: list[LearnSectionItem]


class LearnCourseDetailOut(LearnCourseOut):
    learning_objectives: list[str] = Field(default_factory=list)
    modules: list[LearnModuleItem]


class CompletionOut(CamelModel):
    lesson_id: uuid.UUID
    completed: bool
    completed_lessons: int
    total_lessons: int
    progress_percent: int
    status: Literal["not_started", "in_progress", "completed"] = "not_started"
    completed_at: datetime | None = None


class ImportPackageOut(CamelModel):
    id: uuid.UUID
    kind: str
    status: str
    filename: str
    size_bytes: int | None = None
    sha256: str | None = None
    error_code: str | None = None
    error_message: str | None = None
    created_at: datetime
    uploaded_at: datetime | None = None
    manifest_sha256: str | None = None
    report: dict[str, Any] | None = None
