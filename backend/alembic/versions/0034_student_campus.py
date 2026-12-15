"""Student campus assignment (additive).

Revises 0033. Adds ``student_profiles.campus_id`` (nullable) with a composite foreign key
``(tenant_id, campus_id) -> campuses (tenant_id, id)``, so a student can only point at a campus of the SAME
institution, enforced by the database as well as by the API.

Existing students are NOT touched: their ``campus_id`` stays NULL ("not assigned") until an authorised
administrator chooses a campus. Nothing is inferred or defaulted. The API requires a campus for every NEW student
(create and CSV import); the column stays nullable only for those legacy rows.

Downgrade drops the index, the constraint and the column (campus assignments are lost; restore a dump instead
on a database that holds real data).
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0034"
down_revision: str | None = "0033"
branch_labels: None = None
depends_on: None = None


def _x(sql: str) -> None:
    op.execute(sa.text(sql))


def upgrade() -> None:
    _x("ALTER TABLE student_profiles ADD COLUMN campus_id uuid")
    _x(
        """
        ALTER TABLE student_profiles ADD CONSTRAINT fk_student_profiles_campus
          FOREIGN KEY (tenant_id, campus_id) REFERENCES campuses (tenant_id, id)
        """
    )
    _x("CREATE INDEX ix_student_profiles_campus ON student_profiles (tenant_id, campus_id)")


def downgrade() -> None:
    _x("DROP INDEX IF EXISTS ix_student_profiles_campus")
    _x("ALTER TABLE student_profiles DROP CONSTRAINT IF EXISTS fk_student_profiles_campus")
    _x("ALTER TABLE student_profiles DROP COLUMN IF EXISTS campus_id")
