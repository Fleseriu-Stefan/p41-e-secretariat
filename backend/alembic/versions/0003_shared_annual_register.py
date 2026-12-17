"""Share registration numbers across document types within each calendar year."""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def replace_counters(replacement: str, scope: tuple[str, ...]) -> None:
    op.drop_constraint("fk_documents_registration_scope", "documents", type_="foreignkey")
    op.drop_constraint("uq_documents_registration", "documents", type_="unique")
    op.create_unique_constraint("uq_documents_registration", "documents", [*scope, "registration_number"])
    op.create_foreign_key("fk_documents_registration_scope", "documents", replacement, scope, scope)
    op.drop_table("doc_counters")
    op.rename_table(replacement, "doc_counters")


def upgrade() -> None:
    connection = op.get_bind()
    # Check before any MySQL DDL, which implicitly commits.
    incompatible_year = connection.scalar(sa.text("""
        SELECT c.registration_year
        FROM doc_counters AS c
        LEFT JOIN documents AS d
            ON d.document_type = c.document_type AND d.registration_year = c.registration_year
        GROUP BY c.registration_year
        HAVING COUNT(d.id) <> COUNT(DISTINCT d.registration_number)
            OR COUNT(d.id) <> COALESCE(MAX(d.registration_number), 0)
            OR MAX(c.last_number) <> COUNT(d.id)
        ORDER BY c.registration_year
        LIMIT 1
    """))
    if incompatible_year is not None:
        raise RuntimeError(f"Existing registration numbers for {incompatible_year} cannot form one gap-free register.")

    replacement = "doc_counters_annual"
    op.create_table(
        replacement,
        sa.Column("registration_year", sa.Integer(), primary_key=True),
        sa.Column("last_number", sa.BigInteger(), nullable=False),
        sa.CheckConstraint("last_number >= 0", name="ck_doc_counters_annual_last_number"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
    )
    op.execute("""
        INSERT INTO doc_counters_annual (registration_year, last_number)
        SELECT registration_year, MAX(last_number)
        FROM doc_counters
        GROUP BY registration_year
    """)
    replace_counters(replacement, ("registration_year",))


def downgrade() -> None:
    connection = op.get_bind()
    incompatible_year = connection.scalar(sa.text("""
        SELECT c.registration_year
        FROM doc_counters AS c
        LEFT JOIN documents AS d ON d.registration_year = c.registration_year
        GROUP BY c.registration_year
        HAVING COUNT(DISTINCT d.document_type) > 1 OR COUNT(d.id) <> MAX(c.last_number)
            OR COUNT(d.id) <> COALESCE(MAX(d.registration_number), 0)
        ORDER BY c.registration_year
        LIMIT 1
    """))
    if incompatible_year is not None:
        raise RuntimeError(f"Annual register for {incompatible_year} cannot be restored as gap-free per-type registers.")

    replacement = "doc_counters_per_type"
    op.create_table(
        replacement,
        sa.Column("document_type", sa.String(64, collation="utf8mb4_bin"), primary_key=True),
        sa.Column("registration_year", sa.Integer(), primary_key=True),
        sa.Column("last_number", sa.BigInteger(), nullable=False),
        sa.CheckConstraint("last_number >= 0", name="ck_doc_counters_last_number"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
    )
    op.execute("""
        INSERT INTO doc_counters_per_type (document_type, registration_year, last_number)
        SELECT document_type, registration_year, MAX(registration_number)
        FROM documents
        GROUP BY document_type, registration_year
    """)
    replace_counters(replacement, ("document_type", "registration_year"))
