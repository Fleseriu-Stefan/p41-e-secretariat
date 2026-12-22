"""Add the Unit 3 request catalog, profiles, schedule, and attachment metadata."""

from datetime import datetime, timedelta
from os import getenv
from zoneinfo import ZoneInfo

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.mysql import insert

from app.request_catalog import UNIT3_CATALOG

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

PROFILE_COLUMNS = (
    ("faculty", sa.String(64)), ("program", sa.String(64)), ("study_cycle", sa.String(64)),
    ("field", sa.String(64)), ("study_year", sa.SmallInteger()), ("group", sa.String(32)),
    ("matriculation_number", sa.String(64)), ("average", sa.Numeric(4, 2)), ("credits", sa.Integer()),
)
SNAPSHOTS = ("profile_snapshot", "workflow_snapshot", "form_schema_snapshot")


def upgrade():
    op.add_column("users", sa.Column("display_name", sa.String(160)))
    for name, kind in PROFILE_COLUMNS:
        op.add_column("students", sa.Column(name, kind))
    op.create_check_constraint("ck_students_average", "students", "average BETWEEN 1.00 AND 10.00")
    op.create_check_constraint("ck_students_credits", "students", "credits >= 0")
    for name in SNAPSHOTS:
        op.add_column("requests", sa.Column(name, sa.JSON()))
    schedule = op.create_table(
        "exam_schedule",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("discipline", sa.String(160), nullable=False),
        sa.Column("discipline_key", sa.String(190, collation="utf8mb4_bin"), nullable=False),
        sa.Column("exam_date", sa.Date(), nullable=False),
        sa.UniqueConstraint("discipline_key", name=op.f("uq_exam_schedule_discipline_key")),
        mysql_engine="InnoDB", mysql_charset="utf8mb4",
    )
    op.create_table(
        "request_attachments",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("request_id", sa.BigInteger(), nullable=False),
        sa.Column("blob_name", sa.String(64, collation="utf8mb4_bin"), nullable=False),
        sa.Column("filename", sa.String(160), nullable=False),
        sa.Column("content_type", sa.String(32), nullable=False),
        sa.Column("size", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["request_id"], ["requests.id"], name=op.f("fk_request_attachments_request_id_requests")),
        sa.UniqueConstraint("blob_name", name=op.f("uq_request_attachments_blob_name")),
        mysql_engine="InnoDB", mysql_charset="utf8mb4",
    )
    op.create_index(op.f("ix_request_attachments_request_id"), "request_attachments", ["request_id"])
    if getenv("APP_ENV") == "development":
        today = datetime.now(ZoneInfo("Europe/Bucharest")).date()
        op.bulk_insert(schedule, [
            {"discipline": label, "discipline_key": label.casefold(), "exam_date": today + timedelta(days=offset)}
            for label, offset in (("Baze de date", 14), ("Tehnologii web", 18), ("Grafică multimedia", 22))
        ])
    types = sa.table(
        "request_types", sa.column("code", sa.String()), sa.column("name", sa.String()),
        *(sa.column(name, sa.JSON()) for name in ("form_schema", "workflow", "rules")),
    )
    statement = insert(types).values(UNIT3_CATALOG)
    op.execute(statement.on_duplicate_key_update(code=types.c.code))


def downgrade():
    op.drop_table("request_attachments")
    op.drop_table("exam_schedule")
    for name in reversed(SNAPSHOTS):
        op.drop_column("requests", name)
    op.drop_constraint("ck_students_credits", "students", type_="check")
    op.drop_constraint("ck_students_average", "students", type_="check")
    for name, _ in reversed(PROFILE_COLUMNS):
        op.drop_column("students", name)
    op.drop_column("users", "display_name")
