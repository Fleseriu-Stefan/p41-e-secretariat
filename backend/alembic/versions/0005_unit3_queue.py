"""Add configured workflow steps, queue indexes, and decision history fields."""

from alembic import op
import sqlalchemy as sa

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("requests", sa.Column("workflow_step", sa.String(64)))
    op.add_column("request_events", sa.Column("action", sa.String(32)))
    op.add_column("request_events", sa.Column("reason", sa.String(500)))
    op.execute("UPDATE requests SET workflow_step = 'submitted' WHERE status = 'submitted' AND workflow_snapshot IS NOT NULL")
    op.create_index("ix_requests_queue_status_created", "requests", ["status", "created_at", "id"])
    op.create_index("ix_requests_queue_type_status_created", "requests", ["request_type_id", "status", "created_at", "id"])


def downgrade():
    op.drop_index("ix_requests_queue_type_status_created", table_name="requests")
    op.drop_index("ix_requests_queue_status_created", table_name="requests")
    op.drop_column("request_events", "reason")
    op.drop_column("request_events", "action")
    op.drop_column("requests", "workflow_step")
