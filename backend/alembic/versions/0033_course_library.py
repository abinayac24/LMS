"""AgnoHire Centralized Course Library (additive; PROPOSED, NOT APPLIED to the live ``lms`` database).

Revises 0024. Adds the governed, provider-independent catalogue METADATA. Course CONTENT is not duplicated:
a catalogue version points (``dataset_key`` + ``package_sha256``) at a package of the existing dataset
catalogue, and an institution's import runs through the existing Dataset Setup pipeline (validate, then import
as a DRAFT course into the institution's own tables). No second course delivery system is created.

Platform-owned tables (no ``tenant_id``; written only while ``app_is_platform()``):

* ``library_providers``: who supplies content (AgnoHire, a Moodle-backup source, SWAYAM, a partner ...).
* ``library_courses``: one global catalogue entry (subject, language, level, type, category, tags).
* ``library_course_versions``: releases of an entry, each bound to a package key + SHA-256.
* ``library_licence_evidence`` (APPEND-ONLY): licence, rights holder, redistribution / commercial / modification
  permissions, attribution, restrictions, validity, evidence reference. The newest row per course is effective;
  withdrawing rights is a new row, never an edit.

Tenant-owned table (forced RLS, ``tenant_id = app_tenant_id()``):

* ``library_selections``: an institution's choice of a catalogue course (one per course per institution), the
  version it selected, and its decision about a newer version (pending / accepted / deferred / declined).
  Import status, history, failures and retries stay in ``dataset_setup_items`` / ``dataset_setup_runs``.

Visibility inside the database (not only the application): institutions can read only PUBLISHED courses, the
published or superseded versions of them, and the licence rows of published courses; drafts, unpublished and
archived entries are visible to platform admins only. Nobody but a platform admin can insert or update the
global tables, and no role can delete.

Downgrade drops the four tables created here (``library_selections`` first); it does not touch course data
created by imports. Never downgrade on a live database that holds selections: restore a verified dump instead.

NOTE (merge with the Super Admin console): the admin id columns in this migration are plain ``uuid`` with NO
foreign key. The old ``platform_admins`` table was retired by 0025; platform staff now live in the console's
separate ``platform.users`` (different schema, different DB roles), so the database cannot check them. The id
must only ever come from the console's signed internal call, never from a browser.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0033"
down_revision: str | None = "0032"
branch_labels: None = None
depends_on: None = None

PROVIDER_TYPES = "'agnohire','moodle_backup','swayam','partner','other'"
COURSE_STATUS = "'draft','published','unpublished','archived'"
VERSION_STATUS = "'draft','published','superseded','withdrawn'"
DECISIONS = "'none','pending','accepted','deferred','declined'"


def _x(sql: str) -> None:
    op.execute(sa.text(sql))


def upgrade() -> None:
    _x(
        f"""
        CREATE TABLE library_providers (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          key text NOT NULL UNIQUE CHECK (key ~ '^[a-z0-9][a-z0-9-]{{1,62}}$'),
          name text NOT NULL CHECK (length(btrim(name)) > 0),
          provider_type text NOT NULL CHECK (provider_type IN ({PROVIDER_TYPES})),
          status text NOT NULL DEFAULT 'active' CHECK (status IN ('active','suspended')),
          website text,
          attribution_text text,
          notes text,
          created_by uuid NOT NULL,
          created_at timestamptz NOT NULL DEFAULT now(),
          updated_at timestamptz NOT NULL DEFAULT now()
        )
        """
    )
    _x(
        f"""
        CREATE TABLE library_courses (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          slug text NOT NULL UNIQUE CHECK (slug ~ '^[a-z0-9][a-z0-9-]{{1,80}}$'),
          provider_id uuid NOT NULL REFERENCES library_providers (id),
          title text NOT NULL CHECK (length(btrim(title)) > 0),
          summary text,
          description text,
          subject text,
          category text,
          language text NOT NULL DEFAULT 'en',
          level text,
          course_type text NOT NULL DEFAULT 'self_paced' CHECK (course_type IN ('self_paced','instructor_led','blended','assessment_only')),
          tags text[] NOT NULL DEFAULT '{{}}',
          owner_attribution text,
          status text NOT NULL DEFAULT 'draft' CHECK (status IN ({COURSE_STATUS})),
          published_at timestamptz,
          created_by uuid NOT NULL,
          created_at timestamptz NOT NULL DEFAULT now(),
          updated_at timestamptz NOT NULL DEFAULT now()
        )
        """
    )
    _x("CREATE INDEX ix_library_courses_browse ON library_courses (status, subject, level, language)")
    _x(
        f"""
        CREATE TABLE library_course_versions (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          course_id uuid NOT NULL REFERENCES library_courses (id),
          version_label text NOT NULL CHECK (length(btrim(version_label)) > 0),
          dataset_key text NOT NULL CHECK (dataset_key ~ '^[a-z0-9][a-z0-9-]{{1,100}}$'),
          package_sha256 text NOT NULL CHECK (package_sha256 ~ '^[0-9a-f]{{64}}$'),
          status text NOT NULL DEFAULT 'draft' CHECK (status IN ({VERSION_STATUS})),
          release_notes text,
          structure_summary jsonb NOT NULL DEFAULT '{{}}'::jsonb,
          published_at timestamptz,
          created_by uuid NOT NULL,
          created_at timestamptz NOT NULL DEFAULT now(),
          updated_at timestamptz NOT NULL DEFAULT now(),
          UNIQUE (course_id, version_label),
          CHECK (status <> 'published' OR published_at IS NOT NULL)
        )
        """
    )
    # at most one published release per course; a package (key + digest) belongs to one release only
    _x("CREATE UNIQUE INDEX uq_library_one_published ON library_course_versions (course_id) WHERE status = 'published'")
    _x(
        "CREATE UNIQUE INDEX uq_library_version_package ON library_course_versions (dataset_key, package_sha256)"
    )
    _x(
        """
        CREATE TABLE library_licence_evidence (
          seq bigserial PRIMARY KEY,
          id uuid NOT NULL DEFAULT gen_random_uuid() UNIQUE,
          course_id uuid NOT NULL REFERENCES library_courses (id),
          licence_name text NOT NULL CHECK (length(btrim(licence_name)) > 0),
          licence_url text,
          rights_holder text NOT NULL CHECK (length(btrim(rights_holder)) > 0),
          evidence_reference text NOT NULL CHECK (length(btrim(evidence_reference)) > 0),
          redistribution_allowed boolean NOT NULL,
          commercial_use_allowed boolean NOT NULL,
          modification_allowed boolean NOT NULL,
          attribution_required boolean NOT NULL DEFAULT true,
          usage_restrictions text,
          valid_from date,
          valid_until date,
          recorded_by uuid NOT NULL,
          recorded_at timestamptz NOT NULL DEFAULT now(),
          CHECK (valid_until IS NULL OR valid_from IS NULL OR valid_until >= valid_from)
        )
        """
    )
    _x("CREATE INDEX ix_library_licence_course ON library_licence_evidence (course_id, seq DESC)")
    # tenant table
    _x(
        f"""
        CREATE TABLE library_selections (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          course_id uuid NOT NULL REFERENCES library_courses (id),
          version_id uuid NOT NULL REFERENCES library_course_versions (id),
          dataset_key text NOT NULL,
          status text NOT NULL DEFAULT 'selected' CHECK (status IN ('selected','import_requested','withdrawn')),
          update_decision text NOT NULL DEFAULT 'none' CHECK (update_decision IN ({DECISIONS})),
          update_version_id uuid REFERENCES library_course_versions (id),
          decided_by uuid,
          decided_at timestamptz,
          selected_by uuid NOT NULL,
          created_at timestamptz NOT NULL DEFAULT now(),
          updated_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT uq_library_selections_tenant_id_id UNIQUE (tenant_id, id),
          CONSTRAINT uq_library_selections_course UNIQUE (tenant_id, course_id)
        )
        """
    )
    _x("CREATE INDEX ix_library_selections_owner ON library_selections (tenant_id, created_at DESC)")
    for t in ("library_providers", "library_courses", "library_course_versions", "library_selections"):
        _x(f"CREATE TRIGGER trg_{t}_updated_at BEFORE UPDATE ON {t} FOR EACH ROW EXECUTE FUNCTION set_updated_at()")

    # ---- row level security -------------------------------------------------------------------------------
    for t in ("library_providers", "library_courses", "library_course_versions", "library_licence_evidence", "library_selections"):
        _x(f"ALTER TABLE {t} ENABLE ROW LEVEL SECURITY")
        _x(f"ALTER TABLE {t} FORCE ROW LEVEL SECURITY")
        _x(f"REVOKE ALL ON {t} FROM lms_app")
    _x("CREATE POLICY library_providers_read ON library_providers FOR SELECT USING (app_is_platform() OR status = 'active')")
    _x("CREATE POLICY library_courses_read ON library_courses FOR SELECT USING (app_is_platform() OR status = 'published')")
    _x(
        "CREATE POLICY library_versions_read ON library_course_versions FOR SELECT USING (app_is_platform() OR ("
        "status IN ('published','superseded') AND EXISTS (SELECT 1 FROM library_courses c WHERE c.id = course_id AND c.status = 'published')))"
    )
    _x(
        "CREATE POLICY library_licence_read ON library_licence_evidence FOR SELECT USING (app_is_platform() OR "
        "EXISTS (SELECT 1 FROM library_courses c WHERE c.id = course_id AND c.status = 'published'))"
    )
    for t in ("library_providers", "library_courses", "library_course_versions"):
        _x(f"CREATE POLICY {t}_insert ON {t} FOR INSERT WITH CHECK (app_is_platform())")
        _x(f"CREATE POLICY {t}_update ON {t} FOR UPDATE USING (app_is_platform()) WITH CHECK (app_is_platform())")
        _x(f"GRANT SELECT, INSERT, UPDATE ON {t} TO lms_app")
    _x("CREATE POLICY library_licence_insert ON library_licence_evidence FOR INSERT WITH CHECK (app_is_platform())")
    _x("GRANT SELECT, INSERT ON library_licence_evidence TO lms_app")
    _x("GRANT USAGE ON SEQUENCE library_licence_evidence_seq_seq TO lms_app")
    _x(
        "CREATE TRIGGER library_licence_evidence_append_only BEFORE UPDATE OR DELETE ON library_licence_evidence "
        "FOR EACH ROW EXECUTE FUNCTION dataset_governance_append_only()"
    )
    _x(
        "CREATE TRIGGER library_licence_evidence_no_truncate BEFORE TRUNCATE ON library_licence_evidence "
        "FOR EACH STATEMENT EXECUTE FUNCTION dataset_governance_append_only()"
    )
    _x(
        "CREATE POLICY tenant_isolation ON library_selections "
        "USING (tenant_id = app_tenant_id()) WITH CHECK (tenant_id = app_tenant_id())"
    )
    _x("GRANT SELECT, INSERT, UPDATE ON library_selections TO lms_app")


def downgrade() -> None:
    for t in (
        "library_selections",
        "library_licence_evidence",
        "library_course_versions",
        "library_courses",
        "library_providers",
    ):
        _x(f"DROP TABLE IF EXISTS {t}")
