"""users_app_select: a signed-in user reads their OWN row (the check that authenticates a request).

Revision ID: p0004

In the reference, `users_app_select` also let a user read the members of their organization or
workspace through the membership tables. Those tables are not part of the `platform` schema (a
customer's people live in the LMS), so 0001 left the policy out entirely; without it the app role
cannot read `users` and every authenticated call is refused. This restores the self-read part only.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "p0004"
down_revision: str | None = "p0003"
branch_labels: None = None
depends_on: None = None


def upgrade() -> None:
    op.execute(
        sa.text(
            "CREATE POLICY users_app_select ON platform.users FOR SELECT TO agnohire_app "
            "USING (id = platform.app_user_id())"
        )
    )


def downgrade() -> None:
    op.execute(sa.text("DROP POLICY IF EXISTS users_app_select ON platform.users"))
