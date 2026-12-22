# Database schema

The Alembic revisions create these MySQL 8.4 InnoDB tables with UTF-8 support.

```mermaid
erDiagram
    USERS ||--o| STUDENTS : "has profile"
    USERS ||--o{ AUTH_SESSIONS : "signs in"
    USERS ||--o{ REQUEST_EVENTS : "records"
    STUDENTS ||--o{ REQUESTS : "submits"
    REQUEST_TYPES ||--o{ REQUESTS : "defines"
    REQUESTS ||--o{ REQUEST_EVENTS : "tracks"
    REQUESTS ||--o{ REQUEST_ATTACHMENTS : "has"
    REQUESTS ||--o{ DOCUMENTS : "produces"
    DOC_COUNTERS ||--o{ DOCUMENTS : "numbers"

    USERS {
        bigint id PK
        string email UK
        string display_name
        string password_hash
        datetime temporary_password_expires_at
        string role
    }
    STUDENTS {
        bigint id PK
        bigint user_id FK, UK
        string faculty
        string program
        string study_cycle
        string field
        int study_year
        string group
        string matriculation_number
        decimal average
        int credits
    }
    AUTH_SESSIONS {
        binary token_digest PK
        bigint user_id FK
        datetime expires_at
    }
    LOGIN_RATE_LIMITS {
        binary bucket_key PK
        bigint window_started_at
        int attempts
    }
    REQUEST_TYPES {
        bigint id PK
        string code UK
        string name
        json form_schema
        json workflow
        json rules
    }
    REQUESTS {
        bigint id PK
        bigint student_id FK
        bigint request_type_id FK
        string status
        json form_data
        json profile_snapshot
        json workflow_snapshot
        json form_schema_snapshot
        string workflow_step
        datetime created_at
    }
    REQUEST_EVENTS {
        bigint id PK
        bigint request_id FK
        bigint actor_user_id FK
        string previous_status
        string action
        string reason
        string new_status
        datetime occurred_at
    }
    EXAM_SCHEDULE {
        bigint id PK
        string discipline
        string discipline_key UK
        date exam_date
    }
    REQUEST_ATTACHMENTS {
        bigint id PK
        bigint request_id FK
        string blob_name UK
        string filename
        string content_type
        int size
    }
    DOC_COUNTERS {
        int registration_year PK
        bigint last_number
    }
    DOCUMENTS {
        bigint id PK
        bigint request_id FK
        string document_type
        int registration_year FK
        bigint registration_number
        string verification_code UK
        datetime registered_at
    }
    HOLIDAYS {
        date date PK
        string name
    }
```

- `users.role` accepts `student`, `secretary`, `approver`, and `admin`.
- `request_events` keeps status history in ID order within each request. The first event can omit the previous status.
- `doc_counters` has one row per calendar year. The year is a foreign key in `documents`.
- `documents` has a unique key on registration year and registration number. Numbers are positive and committed with their counter update.
- `holidays` stores dated exclusions. Working-day calculations also accept academic closures as date inputs.
- `login_rate_limits` stores hashed account and IP bucket keys and their current attempt windows.

See the [initial revision](../backend/alembic/versions/0001_initial_application_schema.py), the [login rate-limit revision](../backend/alembic/versions/0002_login_rate_limits.py), and the [shared register revision](../backend/alembic/versions/0003_shared_annual_register.py) for column definitions and constraints.
