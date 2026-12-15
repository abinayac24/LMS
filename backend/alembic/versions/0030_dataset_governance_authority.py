"""Trusted dataset-governance authority: source registry, reviewer decisions, scan records (additive).

Revises 0021. Adds THREE platform-owned, append-only tables. They hold no tenant data and no tenant_id:

* ``dataset_source_registrations``: the server-side classification of a catalogue key (``external`` or a
  pinned ``native`` package). Registered by an authenticated platform admin only. A registered external
  key can never be un-registered (one external row per key; native pins are one row per key AND package
  version, so a new native version is pinned without touching the old pin), so stripping markers from a package or its catalog.json cannot make it
  look native again.
* ``dataset_review_decisions``: every approve / reject / revoke of an external package, with the
  authenticated reviewer (platform admin id + email snapshot), the mandatory reason, the package SHA-256
  and the SHA-256 of the review record the decision was made on. The newest row per key is the verdict;
  older rows are the immutable history.
* ``dataset_scan_records``: malware scans executed BY THE SERVER (scanner name/version, result, counts,
  evidence), bound to the package SHA-256.

Gating (database, not just application): RLS is ENABLED and FORCED. Everybody may SELECT (the catalogue
must read the verdict while building a tenant request), but INSERT is allowed only while
``app_is_platform()`` (the transaction-local flag set for authenticated platform admins). ``lms_app`` has
SELECT and INSERT only, and a trigger refuses UPDATE/DELETE/TRUNCATE for every role, so history cannot be
rewritten.

Downgrade drops the three tables (decisions and scan evidence are lost; tenant data is not touched).

NOTE (merge with the Super Admin console): the admin id columns in this migration are plain ``uuid`` with NO
foreign key. The old ``platform_admins`` table was retired by 0025; platform staff now live in the console's
separate ``platform.users`` (different schema, different DB roles), so the database cannot check them. The id
must only ever come from the console's signed internal call, never from a browser.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0030"
down_revision: str | None = "0029"
branch_labels: None = None
depends_on: None = None

TABLES = ("dataset_source_registrations", "dataset_review_decisions", "dataset_scan_records")


def _x(sql: str) -> None:
    op.execute(sa.text(sql))


def upgrade() -> None:
    _x(
        """
        CREATE TABLE dataset_source_registrations (
          seq bigserial PRIMARY KEY,
          id uuid NOT NULL DEFAULT gen_random_uuid() UNIQUE,
          dataset_key text NOT NULL,
          classification text NOT NULL CHECK (classification IN ('external','native')),
          source_type text,
          source_reference text,
          package_sha256 text CHECK (package_sha256 IS NULL OR package_sha256 ~ '^[0-9a-f]{64}$'),
          reason text NOT NULL CHECK (length(btrim(reason)) > 0),
          registered_by uuid NOT NULL,
          registered_at timestamptz NOT NULL DEFAULT now(),
          CHECK (classification <> 'external' OR (source_type IS NOT NULL AND source_reference IS NOT NULL)),
          CHECK (classification <> 'native' OR package_sha256 IS NOT NULL)
        )
        """
    )
    # one permanent external registration per key; one native pin per (key, package version)
    _x(
        "CREATE UNIQUE INDEX uq_dataset_registration_external ON dataset_source_registrations (dataset_key) "
        "WHERE classification = 'external'"
    )
    _x(
        "CREATE UNIQUE INDEX uq_dataset_registration_native ON dataset_source_registrations (dataset_key, package_sha256) "
        "WHERE classification = 'native'"
    )
    _x(
        """
        CREATE TABLE dataset_scan_records (
          seq bigserial PRIMARY KEY,
          id uuid NOT NULL DEFAULT gen_random_uuid() UNIQUE,
          dataset_key text NOT NULL,
          package_sha256 text NOT NULL CHECK (package_sha256 ~ '^[0-9a-f]{64}$'),
          status text NOT NULL CHECK (status IN ('clean','infected','failed','unavailable','inconclusive')),
          scanner_name text,
          scanner_version text,
          files_scanned integer,
          infected_count integer,
          evidence jsonb NOT NULL DEFAULT '{}'::jsonb,
          scanned_at timestamptz NOT NULL DEFAULT now(),
          requested_by uuid NOT NULL
        )
        """
    )
    _x(
        "CREATE INDEX ix_dataset_scan_key_sha ON dataset_scan_records (dataset_key, package_sha256, seq DESC)"
    )
    _x(
        """
        CREATE TABLE dataset_review_decisions (
          seq bigserial PRIMARY KEY,
          id uuid NOT NULL DEFAULT gen_random_uuid() UNIQUE,
          dataset_key text NOT NULL,
          package_sha256 text NOT NULL CHECK (package_sha256 ~ '^[0-9a-f]{64}$'),
          review_sha256 text CHECK (review_sha256 IS NULL OR review_sha256 ~ '^[0-9a-f]{64}$'),
          decision text NOT NULL CHECK (decision IN ('approved','rejected','revoked')),
          reason text NOT NULL CHECK (length(btrim(reason)) > 0),
          scan_record_id uuid REFERENCES dataset_scan_records (id),
          reviewer_id uuid NOT NULL,
          reviewer_email text NOT NULL,
          decided_at timestamptz NOT NULL DEFAULT now(),
          CHECK (decision <> 'approved' OR (review_sha256 IS NOT NULL AND scan_record_id IS NOT NULL))
        )
        """
    )
    _x("CREATE INDEX ix_dataset_decisions_key ON dataset_review_decisions (dataset_key, seq DESC)")
    _x(
        """
        CREATE FUNCTION dataset_governance_append_only() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
          RAISE EXCEPTION '% is append-only', TG_TABLE_NAME USING ERRCODE = '42501';
        END $$
        """
    )
    for t in TABLES:
        _x(f"ALTER TABLE {t} ENABLE ROW LEVEL SECURITY")
        _x(f"ALTER TABLE {t} FORCE ROW LEVEL SECURITY")
        _x(f"CREATE POLICY {t}_read ON {t} FOR SELECT USING (true)")
        _x(f"CREATE POLICY {t}_insert ON {t} FOR INSERT WITH CHECK (app_is_platform())")
        _x(f"GRANT SELECT, INSERT ON {t} TO lms_app")
        _x(f"GRANT USAGE ON SEQUENCE {t}_seq_seq TO lms_app")
        _x(
            f"CREATE TRIGGER {t}_append_only BEFORE UPDATE OR DELETE ON {t} "
            "FOR EACH ROW EXECUTE FUNCTION dataset_governance_append_only()"
        )
        _x(
            f"CREATE TRIGGER {t}_no_truncate BEFORE TRUNCATE ON {t} "
            "FOR EACH STATEMENT EXECUTE FUNCTION dataset_governance_append_only()"
        )


def downgrade() -> None:
    for t in ("dataset_review_decisions", "dataset_scan_records", "dataset_source_registrations"):
        _x(f"DROP TABLE IF EXISTS {t}")
    _x("DROP FUNCTION IF EXISTS dataset_governance_append_only()")
