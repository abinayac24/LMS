"""Phase 4A: in-app notification centre.

Revision ID: 0017
Revises: 0016

One new tenant table, ``notifications``: a per-recipient inbox row (category, kind, title, short
body, priority, destination as resource type + id, optional course) with read / dismissed state.
Rows are created by the outbox worker from existing domain events; the recipient is always
re-derived server-side. ``UNIQUE (tenant_id, user_id, dedupe_key)`` makes creation idempotent, so
a retried outbox event or reminder job can never produce a duplicate.

Security: ENABLE + FORCE row level security on ``tenant_id``; the course reference is a composite
tenant foreign key (cascade, so a deleted course takes its notices with it). ``lms_app`` may
SELECT, INSERT and DELETE (retention) and UPDATE only ``read_at`` / ``dismissed_at``; the API
always filters by the caller's user id.

Retention (worker job ``purge_notifications``): read or dismissed notices after 90 days, anything
after 180 days.
"""

from alembic import op

revision: str = "0017"
down_revision: str | None = "0016"
branch_labels: None = None
depends_on: None = None


def _x(sql: str) -> None:
    op.execute(sql)


def upgrade() -> None:
    _x(
        """
        CREATE TABLE notifications (
          id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          tenant_id uuid NOT NULL REFERENCES tenants (id),
          user_id uuid NOT NULL,
          category text NOT NULL,
          kind text NOT NULL,
          title text NOT NULL,
          body text NOT NULL DEFAULT '',
          priority text NOT NULL DEFAULT 'normal',
          resource_type text,
          resource_id uuid,
          course_id uuid,
          dedupe_key text NOT NULL,
          read_at timestamptz,
          dismissed_at timestamptz,
          created_at timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT uq_notifications_tenant_id_id UNIQUE (tenant_id, id),
          CONSTRAINT uq_notifications_dedupe UNIQUE (tenant_id, user_id, dedupe_key),
          CONSTRAINT ck_notifications_category
            CHECK (category IN ('learning', 'assignments', 'announcements', 'staff')),
          CONSTRAINT ck_notifications_priority CHECK (priority IN ('low', 'normal', 'high')),
          CONSTRAINT fk_notifications_course FOREIGN KEY (tenant_id, course_id)
            REFERENCES courses (tenant_id, id) ON DELETE CASCADE
        )
        """
    )
    _x(
        "CREATE INDEX idx_notifications_inbox ON notifications "
        "(tenant_id, user_id, created_at DESC, id DESC) WHERE dismissed_at IS NULL"
    )
    _x(
        "CREATE INDEX idx_notifications_unread ON notifications (tenant_id, user_id) "
        "WHERE read_at IS NULL AND dismissed_at IS NULL"
    )
    _x("CREATE INDEX idx_notifications_created ON notifications (created_at)")
    _x("ALTER TABLE notifications ENABLE ROW LEVEL SECURITY")
    _x("ALTER TABLE notifications FORCE ROW LEVEL SECURITY")
    _x(
        "CREATE POLICY tenant_isolation ON notifications "
        "USING (tenant_id = app_tenant_id()) WITH CHECK (tenant_id = app_tenant_id())"
    )
    _x("REVOKE ALL ON notifications FROM lms_app")
    _x("GRANT SELECT, INSERT, DELETE, UPDATE (read_at, dismissed_at) ON notifications TO lms_app")


def downgrade() -> None:
    _x("DROP TABLE IF EXISTS notifications")
