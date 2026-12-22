"""Add seven-day temporary passwords for admin-managed pilot accounts."""

from alembic import op
import sqlalchemy as sa

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("users", sa.Column("temporary_password_expires_at", sa.DateTime()))


def downgrade():
    connection = op.get_bind()
    if connection.scalar(sa.text("SELECT id FROM users WHERE temporary_password_expires_at IS NOT NULL LIMIT 1")) is not None:
        raise RuntimeError("Cannot downgrade while accounts have temporary passwords.")
    op.drop_column("users", "temporary_password_expires_at")
