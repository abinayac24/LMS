# ruff: noqa: E501
"""Plans, features and subscriptions (Phase 1 of the plan/billing work).

Revision ID: p0005
Revises: p0004

What an institution may use is DATA, not code:

* `features`            the catalogue of product modules a plan can include (adding one is a row).
* `limit_definitions`   the catalogue of numeric limits (campuses, students, ...).
* `plans`               a plan: name (editable, also for built-in plans), price, term, status.
* `plan_features`       per plan and feature: included, and what happens AFTER the grace period for the
                        institution staff (5173) and for students (5174): full / view_only / hidden.
* `plan_limits`         per plan and limit: a value, NULL = unlimited.
* `subscriptions`       one per organization (an LMS tenant): plan, purchase timestamp, term end, an
                        optional grace override in SECONDS. Trial / grace / restricted are DERIVED from
                        the timestamps (never stored), so they are exact to the second.
* `subscription_terms`  the ledger of terms (Phase 3 appends to it when a plan is renewed).

Platform-only, like `organization_profiles`: ENABLE + FORCE RLS, readable and writable by
`agnohire_platform` alone. Existing organizations are untouched: the legacy plan is assigned by
`scripts/backfill_entitlements.py`, and an organization with no subscription is unrestricted.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "p0005"
down_revision: str | None = "p0004"
branch_labels: None = None
depends_on: None = None

STATEMENTS = [
    """
    CREATE TABLE platform.features (
        key text PRIMARY KEY,
        name text NOT NULL,
        description text NOT NULL DEFAULT '',
        portal text NOT NULL DEFAULT 'staff',
        is_core boolean NOT NULL DEFAULT false,
        status text NOT NULL DEFAULT 'available',
        sort_order integer NOT NULL DEFAULT 100,
        created_at timestamptz NOT NULL DEFAULT now(),
        updated_at timestamptz NOT NULL DEFAULT now(),
        version integer NOT NULL DEFAULT 1,
        CONSTRAINT ck_features_key CHECK (key ~ '^[a-z][a-z0-9_]{1,40}$'),
        CONSTRAINT ck_features_name CHECK (btrim(name) <> ''),
        CONSTRAINT ck_features_portal CHECK (portal IN ('staff', 'student', 'both')),
        CONSTRAINT ck_features_status CHECK (status IN ('available', 'coming_soon'))
    )
    """,
    """
    CREATE TABLE platform.limit_definitions (
        key text PRIMARY KEY,
        name text NOT NULL,
        unit text NOT NULL DEFAULT 'count',
        sort_order integer NOT NULL DEFAULT 100,
        created_at timestamptz NOT NULL DEFAULT now(),
        CONSTRAINT ck_limit_definitions_key CHECK (key ~ '^[a-z][a-z0-9_]{1,40}$'),
        CONSTRAINT ck_limit_definitions_name CHECK (btrim(name) <> '')
    )
    """,
    """
    CREATE TABLE platform.plans (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
        code text NOT NULL,
        name text NOT NULL,
        description text NOT NULL DEFAULT '',
        status text NOT NULL DEFAULT 'active',
        is_builtin boolean NOT NULL DEFAULT false,
        price_minor bigint NOT NULL DEFAULT 0,
        currency text NOT NULL DEFAULT 'USD',
        term_seconds bigint,
        export_when_restricted boolean NOT NULL DEFAULT true,
        created_by uuid REFERENCES platform.users (id),
        updated_by uuid REFERENCES platform.users (id),
        created_at timestamptz NOT NULL DEFAULT now(),
        updated_at timestamptz NOT NULL DEFAULT now(),
        version integer NOT NULL DEFAULT 1,
        CONSTRAINT ck_plans_code CHECK (code ~ '^[a-z][a-z0-9_]{1,40}$'),
        CONSTRAINT ck_plans_name CHECK (btrim(name) <> ''),
        CONSTRAINT ck_plans_status CHECK (status IN ('active', 'archived')),
        CONSTRAINT ck_plans_price CHECK (price_minor >= 0),
        CONSTRAINT ck_plans_currency CHECK (currency ~ '^[A-Z]{3}$'),
        CONSTRAINT ck_plans_term CHECK (term_seconds IS NULL OR term_seconds > 0)
    )
    """,
    "CREATE UNIQUE INDEX ux_plans_code ON platform.plans (code)",
    "CREATE UNIQUE INDEX ux_plans_name ON platform.plans (lower(name))",
    """
    CREATE TABLE platform.plan_features (
        plan_id uuid NOT NULL REFERENCES platform.plans (id) ON DELETE CASCADE,
        feature_key text NOT NULL REFERENCES platform.features (key) ON DELETE RESTRICT,
        included boolean NOT NULL DEFAULT true,
        staff_after_grace text NOT NULL DEFAULT 'view_only',
        student_after_grace text NOT NULL DEFAULT 'view_only',
        PRIMARY KEY (plan_id, feature_key),
        CONSTRAINT ck_plan_features_staff CHECK (staff_after_grace IN ('full', 'view_only', 'hidden')),
        CONSTRAINT ck_plan_features_student CHECK (student_after_grace IN ('full', 'view_only', 'hidden'))
    )
    """,
    """
    CREATE TABLE platform.plan_limits (
        plan_id uuid NOT NULL REFERENCES platform.plans (id) ON DELETE CASCADE,
        limit_key text NOT NULL REFERENCES platform.limit_definitions (key) ON DELETE RESTRICT,
        value bigint,
        PRIMARY KEY (plan_id, limit_key),
        CONSTRAINT ck_plan_limits_value CHECK (value IS NULL OR value >= 0)
    )
    """,
    """
    CREATE TABLE platform.subscriptions (
        organization_id uuid PRIMARY KEY REFERENCES public.tenants (id) ON DELETE RESTRICT,
        plan_id uuid NOT NULL REFERENCES platform.plans (id) ON DELETE RESTRICT,
        plan_version integer NOT NULL,
        status text NOT NULL DEFAULT 'active',
        purchased_at timestamptz NOT NULL DEFAULT now(),
        term_start timestamptz NOT NULL DEFAULT now(),
        term_end timestamptz,
        grace_seconds bigint,
        created_by uuid REFERENCES platform.users (id),
        updated_by uuid REFERENCES platform.users (id),
        created_at timestamptz NOT NULL DEFAULT now(),
        updated_at timestamptz NOT NULL DEFAULT now(),
        version integer NOT NULL DEFAULT 1,
        CONSTRAINT ck_subscriptions_status CHECK (status IN ('active', 'suspended', 'cancelled')),
        CONSTRAINT ck_subscriptions_grace CHECK (grace_seconds IS NULL OR grace_seconds >= 0),
        CONSTRAINT ck_subscriptions_term CHECK (term_end IS NULL OR term_end > term_start)
    )
    """,
    "CREATE INDEX ix_subscriptions_plan ON platform.subscriptions (plan_id)",
    """
    CREATE TABLE platform.subscription_terms (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
        organization_id uuid NOT NULL REFERENCES public.tenants (id) ON DELETE RESTRICT,
        plan_id uuid NOT NULL REFERENCES platform.plans (id) ON DELETE RESTRICT,
        term_start timestamptz NOT NULL,
        term_end timestamptz,
        source text NOT NULL,
        reason text,
        created_by uuid REFERENCES platform.users (id),
        created_at timestamptz NOT NULL DEFAULT now(),
        CONSTRAINT ck_subscription_terms_source CHECK (source IN ('initial', 'renewal', 'extension', 'legacy')),
        CONSTRAINT ck_subscription_terms_span CHECK (term_end IS NULL OR term_end > term_start)
    )
    """,
    "CREATE INDEX ix_subscription_terms_org ON platform.subscription_terms (organization_id, term_start)",
]

PLATFORM_TABLES = (
    "features",
    "limit_definitions",
    "plans",
    "plan_features",
    "plan_limits",
    "subscriptions",
    "subscription_terms",
)
# Tables that carry `version` / `updated_at` and are bumped on every update.
TOUCHED = ("features", "plans", "subscriptions")

# key, name, description, portal, is_core, status, sort
FEATURES = [
    (
        "core",
        "Core institution",
        "Dashboard, institution profile, campuses, departments, notifications, built-in roles.",
        "both",
        True,
        "available",
        10,
    ),
    (
        "academic_structure",
        "Academic structure",
        "Programs, qualifications, academic years, semesters, batches, sections and the academic calendar.",
        "staff",
        False,
        "available",
        20,
    ),
    (
        "people_management",
        "People management",
        "Faculty, trainers, department heads, students and enrollment.",
        "staff",
        False,
        "available",
        30,
    ),
    (
        "bulk_tools",
        "Bulk import and export",
        "CSV import of people and CSV export of lists.",
        "staff",
        False,
        "available",
        40,
    ),
    (
        "custom_roles",
        "Custom roles",
        "Create and edit the institution's own roles and permissions.",
        "staff",
        False,
        "available",
        50,
    ),
    (
        "lms_courses",
        "Courses and learning",
        "Courses, the course builder, categories, assignment to students, progress and coursework.",
        "both",
        False,
        "available",
        60,
    ),
    (
        "rich_media",
        "Rich media",
        "Upload and preview of documents, PDFs and video in lessons.",
        "both",
        False,
        "available",
        70,
    ),
    (
        "student_portal",
        "Student portal",
        "The student application (5174).",
        "student",
        False,
        "available",
        80,
    ),
    (
        "email_settings",
        "Own email settings",
        "The institution's own SMTP configuration.",
        "staff",
        False,
        "available",
        90,
    ),
    (
        "audit_advanced",
        "Advanced audit",
        "Full audit history for the institution.",
        "staff",
        False,
        "available",
        100,
    ),
    (
        "placement",
        "Placement",
        "Placement officers and the placement area.",
        "both",
        False,
        "available",
        110,
    ),
    (
        "assessments",
        "Assessments",
        "Quizzes and exams (not built yet).",
        "student",
        False,
        "coming_soon",
        200,
    ),
    (
        "coding",
        "Coding practice",
        "Coding labs (not built yet).",
        "student",
        False,
        "coming_soon",
        210,
    ),
    (
        "training",
        "Training",
        "Training programs (not built yet).",
        "student",
        False,
        "coming_soon",
        220,
    ),
    (
        "practice",
        "Practice",
        "Practice sets (not built yet).",
        "student",
        False,
        "coming_soon",
        230,
    ),
    (
        "communication",
        "Communication",
        "Messaging and announcements (not built yet).",
        "both",
        False,
        "coming_soon",
        240,
    ),
    (
        "analytics",
        "Learning analytics",
        "Progress analytics and reports (not built yet).",
        "both",
        False,
        "coming_soon",
        250,
    ),
]

LIMITS = [
    ("max_campuses", "Campuses", "count", 10),
    ("max_students", "Active students", "count", 20),
    ("max_staff", "Staff, faculty and trainers", "count", 30),
    ("max_courses", "Courses", "count", 40),
    ("storage_gb", "File storage", "GB", 50),
    ("max_upload_mb", "Largest single upload", "MB", 60),
]

AVAILABLE = [f[0] for f in FEATURES if f[5] == "available"]
STARTER = [
    "core",
    "academic_structure",
    "people_management",
    "bulk_tools",
    "lms_courses",
    "student_portal",
]
PROFESSIONAL = [
    *STARTER,
    "custom_roles",
    "rich_media",
    "email_settings",
    "audit_advanced",
    "placement",
]

# code, name, description, price_minor, term_seconds, features, limits (None = unlimited)
PLANS = [
    (
        "enterprise_legacy",
        "Enterprise (legacy)",
        "Assigned to institutions that existed before plans: every feature, no limits, no end date.",
        None,
        AVAILABLE,
        {k: None for k, *_ in LIMITS},
    ),
    (
        "starter",
        "Starter",
        "Small coaching centre or single-campus school.",
        31_536_000,
        STARTER,
        {
            "max_campuses": 1,
            "max_students": 500,
            "max_staff": 25,
            "max_courses": 25,
            "storage_gb": 10,
            "max_upload_mb": 50,
        },
    ),
    (
        "professional",
        "Professional",
        "Multi-department college.",
        31_536_000,
        PROFESSIONAL,
        {
            "max_campuses": 5,
            "max_students": 5000,
            "max_staff": 250,
            "max_courses": 250,
            "storage_gb": 100,
            "max_upload_mb": 200,
        },
    ),
    (
        "enterprise",
        "Enterprise",
        "University or group of campuses. Limits are set per customer.",
        31_536_000,
        AVAILABLE,
        {k: None for k, *_ in LIMITS},
    ),
    (
        "trial",
        "Trial",
        "Time-limited trial with the Professional features.",
        1_209_600,
        PROFESSIONAL,
        {
            "max_campuses": 1,
            "max_students": 100,
            "max_staff": 10,
            "max_courses": 10,
            "storage_gb": 5,
            "max_upload_mb": 50,
        },
    ),
]


def upgrade() -> None:
    bind = op.get_bind()
    for stmt in STATEMENTS:
        bind.execute(sa.text(stmt))
    for table in TOUCHED:
        bind.execute(
            sa.text(
                f"CREATE TRIGGER trg_{table}_touch BEFORE UPDATE ON platform.{table} "
                "FOR EACH ROW EXECUTE FUNCTION platform.touch_row()"
            )
        )
    bind.execute(
        sa.text(
            "CREATE TRIGGER trg_plans_immutable BEFORE UPDATE ON platform.plans "
            "FOR EACH ROW EXECUTE FUNCTION platform.prevent_column_change('id', 'code', 'is_builtin', 'created_at')"
        )
    )

    # Seed the catalogues and the built-in plans (all editable in the console, including the names).
    for key, name, description, portal, is_core, status, sort in FEATURES:
        bind.execute(
            sa.text(
                "INSERT INTO platform.features (key, name, description, portal, is_core, status, sort_order) "
                "VALUES (:key, :name, :description, :portal, :is_core, :status, :sort)"
            ),
            {
                "key": key,
                "name": name,
                "description": description,
                "portal": portal,
                "is_core": is_core,
                "status": status,
                "sort": sort,
            },
        )
    for key, name, unit, sort in LIMITS:
        bind.execute(
            sa.text(
                "INSERT INTO platform.limit_definitions (key, name, unit, sort_order) VALUES (:key, :name, :unit, :sort)"
            ),
            {"key": key, "name": name, "unit": unit, "sort": sort},
        )
    for code, name, description, term_seconds, included, limits in PLANS:
        plan_id = bind.execute(
            sa.text(
                "INSERT INTO platform.plans (code, name, description, is_builtin, term_seconds) "
                "VALUES (:code, :name, :description, true, :term) RETURNING id"
            ),
            {"code": code, "name": name, "description": description, "term": term_seconds},
        ).scalar_one()
        for key, *_ in FEATURES:
            bind.execute(
                sa.text(
                    "INSERT INTO platform.plan_features (plan_id, feature_key, included) VALUES (:p, :k, :i)"
                ),
                {"p": plan_id, "k": key, "i": key in included},
            )
        for key, value in limits.items():
            bind.execute(
                sa.text(
                    "INSERT INTO platform.plan_limits (plan_id, limit_key, value) VALUES (:p, :k, :v)"
                ),
                {"p": plan_id, "k": key, "v": value},
            )

    # Lock the tables down AFTER seeding (the migrator has no policy, so FORCE RLS would refuse it).
    for table in PLATFORM_TABLES:
        bind.execute(sa.text(f"ALTER TABLE platform.{table} ENABLE ROW LEVEL SECURITY"))
        bind.execute(sa.text(f"ALTER TABLE platform.{table} FORCE ROW LEVEL SECURITY"))
        bind.execute(
            sa.text(
                f"CREATE POLICY {table}_platform_all ON platform.{table} "
                "TO agnohire_platform USING (true) WITH CHECK (true)"
            )
        )
        grants = (
            "SELECT, INSERT, UPDATE, DELETE"
            if table in ("plan_features", "plan_limits", "plans")
            else "SELECT, INSERT, UPDATE"
        )
        bind.execute(sa.text(f"GRANT {grants} ON platform.{table} TO agnohire_platform"))


def downgrade() -> None:
    for table in reversed(PLATFORM_TABLES):
        op.execute(sa.text(f"DROP TABLE IF EXISTS platform.{table} CASCADE"))
