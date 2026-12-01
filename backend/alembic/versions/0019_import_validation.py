"""Phase 2 step 2: validation results on ``content_imports``.

Revision ID: 0019
Revises: 0018

Two nullable columns on the existing table (no new table, grants and RLS unchanged):

* ``report jsonb``: the structured outcome of package validation (counts, manifest summary, and a
  capped list of structured errors). Never contains file contents or internal error details.
* ``manifest_sha256 text``: digest of the manifest as validated, so a later import step can prove
  it plans from the same manifest.

Downgrade drops both columns.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0019"
down_revision: str | None = "0018"
branch_labels: None = None
depends_on: None = None


def upgrade() -> None:
    op.execute(sa.text("ALTER TABLE content_imports ADD COLUMN report jsonb"))
    op.execute(sa.text("ALTER TABLE content_imports ADD COLUMN manifest_sha256 text"))


def downgrade() -> None:
    op.execute(sa.text("ALTER TABLE content_imports DROP COLUMN IF EXISTS manifest_sha256"))
    op.execute(sa.text("ALTER TABLE content_imports DROP COLUMN IF EXISTS report"))
