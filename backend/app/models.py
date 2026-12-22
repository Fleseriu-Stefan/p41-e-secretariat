import sqlalchemy as sa

metadata = sa.MetaData(
    naming_convention={
        "ix": "ix_%(table_name)s_%(column_0_name)s",
        "uq": "uq_%(table_name)s_%(column_0_name)s",
        "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    }
)

users = sa.Table(
    "users",
    metadata,
    sa.Column("id", sa.BigInteger, primary_key=True),
    sa.Column("email", sa.String(254), nullable=False, unique=True),
    sa.Column("display_name", sa.String(160)),
    sa.Column("password_hash", sa.String(255), nullable=False),
    sa.Column("temporary_password_expires_at", sa.DateTime),
    sa.Column("role", sa.String(16, collation="utf8mb4_bin"), nullable=False),
    sa.CheckConstraint("role IN ('student', 'secretary', 'approver', 'admin')", name="ck_users_role"),
    mysql_engine="InnoDB",
    mysql_charset="utf8mb4",
)

students = sa.Table(
    "students",
    metadata,
    sa.Column("id", sa.BigInteger, primary_key=True),
    sa.Column("user_id", sa.ForeignKey("users.id"), nullable=False, unique=True),
    sa.Column("faculty", sa.String(64)),
    sa.Column("program", sa.String(64)),
    sa.Column("study_cycle", sa.String(64)),
    sa.Column("field", sa.String(64)),
    sa.Column("study_year", sa.SmallInteger),
    sa.Column("group", sa.String(32)),
    sa.Column("matriculation_number", sa.String(64)),
    sa.Column("average", sa.Numeric(4, 2)),
    sa.Column("credits", sa.Integer),
    sa.CheckConstraint("average BETWEEN 1.00 AND 10.00", name="ck_students_average"),
    sa.CheckConstraint("credits >= 0", name="ck_students_credits"),
    mysql_engine="InnoDB",
    mysql_charset="utf8mb4",
)

request_types = sa.Table(
    "request_types",
    metadata,
    sa.Column("id", sa.BigInteger, primary_key=True),
    sa.Column("code", sa.String(64), nullable=False, unique=True),
    sa.Column("name", sa.String(255), nullable=False),
    sa.Column("form_schema", sa.JSON, nullable=False),
    sa.Column("workflow", sa.JSON, nullable=False),
    sa.Column("rules", sa.JSON, nullable=False),
    mysql_engine="InnoDB",
    mysql_charset="utf8mb4",
)

requests = sa.Table(
    "requests",
    metadata,
    sa.Column("id", sa.BigInteger, primary_key=True),
    sa.Column("student_id", sa.ForeignKey("students.id"), nullable=False, index=True),
    sa.Column("request_type_id", sa.ForeignKey("request_types.id"), nullable=False, index=True),
    sa.Column("status", sa.String(64), nullable=False),
    sa.Column("form_data", sa.JSON, nullable=False),
    sa.Column("profile_snapshot", sa.JSON),
    sa.Column("workflow_snapshot", sa.JSON),
    sa.Column("workflow_step", sa.String(64)),
    sa.Column("form_schema_snapshot", sa.JSON),
    sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
    sa.Index("ix_requests_queue_status_created", "status", "created_at", "id"),
    sa.Index("ix_requests_queue_type_status_created", "request_type_id", "status", "created_at", "id"),
    mysql_engine="InnoDB",
    mysql_charset="utf8mb4",
)

request_events = sa.Table(
    "request_events",
    metadata,
    sa.Column("id", sa.BigInteger, primary_key=True),
    sa.Column("request_id", sa.ForeignKey("requests.id"), nullable=False),
    sa.Column("actor_user_id", sa.ForeignKey("users.id"), nullable=False, index=True),
    sa.Column("action", sa.String(32)),
    sa.Column("reason", sa.String(500)),
    sa.Column("previous_status", sa.String(64)),
    sa.Column("new_status", sa.String(64), nullable=False),
    sa.Column("occurred_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
    sa.Index("ix_request_events_request_id_id", "request_id", "id"),
    mysql_engine="InnoDB",
    mysql_charset="utf8mb4",
)

doc_counters = sa.Table(
    "doc_counters",
    metadata,
    sa.Column("registration_year", sa.Integer, primary_key=True),
    sa.Column("last_number", sa.BigInteger, nullable=False),
    sa.CheckConstraint("last_number >= 0", name="ck_doc_counters_annual_last_number"),
    mysql_engine="InnoDB",
    mysql_charset="utf8mb4",
)

documents = sa.Table(
    "documents",
    metadata,
    sa.Column("id", sa.BigInteger, primary_key=True),
    sa.Column("request_id", sa.ForeignKey("requests.id"), nullable=False, index=True),
    sa.Column("document_type", sa.String(64, collation="utf8mb4_bin"), nullable=False),
    sa.Column("registration_year", sa.Integer, nullable=False),
    sa.Column("registration_number", sa.BigInteger, nullable=False),
    sa.Column("verification_code", sa.String(64, collation="utf8mb4_bin"), nullable=False, unique=True),
    sa.Column("registered_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
    sa.ForeignKeyConstraint(
        ("registration_year",),
        ("doc_counters.registration_year",),
        name="fk_documents_registration_scope",
    ),
    sa.UniqueConstraint(
        "registration_year", "registration_number", name="uq_documents_registration"
    ),
    sa.CheckConstraint("registration_number > 0", name="ck_documents_registration_number"),
    mysql_engine="InnoDB",
    mysql_charset="utf8mb4",
)

holidays = sa.Table(
    "holidays",
    metadata,
    sa.Column("date", sa.Date, primary_key=True),
    sa.Column("name", sa.String(255), nullable=False),
    mysql_engine="InnoDB",
    mysql_charset="utf8mb4",
)

auth_sessions = sa.Table(
    "auth_sessions",
    metadata,
    sa.Column("token_digest", sa.BINARY(32), primary_key=True),
    sa.Column("user_id", sa.ForeignKey("users.id"), nullable=False, index=True),
    sa.Column("expires_at", sa.DateTime, nullable=False),
    mysql_engine="InnoDB",
    mysql_charset="utf8mb4",
)

login_rate_limits = sa.Table(
    "login_rate_limits",
    metadata,
    sa.Column("bucket_key", sa.BINARY(32), primary_key=True),
    sa.Column("window_started_at", sa.BigInteger, nullable=False),
    sa.Column("attempts", sa.Integer, nullable=False),
    mysql_engine="InnoDB",
    mysql_charset="utf8mb4",
)

exam_schedule = sa.Table(
    "exam_schedule",
    metadata,
    sa.Column("id", sa.BigInteger, primary_key=True),
    sa.Column("discipline", sa.String(160), nullable=False),
    sa.Column("discipline_key", sa.String(190, collation="utf8mb4_bin"), nullable=False, unique=True),
    sa.Column("exam_date", sa.Date, nullable=False),
    mysql_engine="InnoDB",
    mysql_charset="utf8mb4",
)

request_attachments = sa.Table(
    "request_attachments",
    metadata,
    sa.Column("id", sa.BigInteger, primary_key=True),
    sa.Column("request_id", sa.ForeignKey("requests.id"), nullable=False, index=True),
    sa.Column("blob_name", sa.String(64, collation="utf8mb4_bin"), nullable=False, unique=True),
    sa.Column("filename", sa.String(160), nullable=False),
    sa.Column("content_type", sa.String(32), nullable=False),
    sa.Column("size", sa.Integer, nullable=False),
    mysql_engine="InnoDB",
    mysql_charset="utf8mb4",
)
