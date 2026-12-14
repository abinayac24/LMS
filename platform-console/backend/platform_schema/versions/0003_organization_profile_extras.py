# ruff: noqa: E501
"""organization_profiles: the reference organization type and the country as typed.

Revision ID: p0003
Revises: p0002

The LMS knows five institution types (university, college, institute, school, other); the console
form offers the reference's five (Corporate, University, Education Group, Single Institution,
Training Provider). The console keeps what the operator chose here and sends the closest LMS type
across. The country is free text in the form, but the LMS institution stores an ISO code, so the
typed value is kept here.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "p0003"
down_revision: str | None = "p0002"
branch_labels: None = None
depends_on: None = None


def upgrade() -> None:
    op.execute(
        sa.text(
            "ALTER TABLE platform.organization_profiles "
            "ADD COLUMN organization_type text NOT NULL DEFAULT 'SINGLE_INSTITUTION', "
            "ADD COLUMN country text, "
            "ADD CONSTRAINT ck_org_profiles_type CHECK (organization_type IN "
            "('CORPORATE','UNIVERSITY','EDUCATION_GROUP','SINGLE_INSTITUTION','TRAINING_PROVIDER')), "
            "ADD CONSTRAINT ck_org_profiles_country CHECK (country IS NULL OR btrim(country) <> '')"
        )
    )


def downgrade() -> None:
    op.execute(
        sa.text(
            "ALTER TABLE platform.organization_profiles DROP CONSTRAINT IF EXISTS ck_org_profiles_type, "
            "DROP CONSTRAINT IF EXISTS ck_org_profiles_country, "
            "DROP COLUMN IF EXISTS organization_type, DROP COLUMN IF EXISTS country"
        )
    )
