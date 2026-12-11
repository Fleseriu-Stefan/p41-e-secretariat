# Architecture — P41 E-secretariat

<!-- graffino-agentic:begin v1 -->
> Keep this page current as the structure changes. The implementation is the evidence for deployed behavior.
<!-- graffino-agentic:end -->

## Overview

Slice 1a provides Compose, the MySQL schema and migrations, and the two core functions.
The following diagram shows the target runtime after the frontend and deployment slices.
The request portal serves student, secretary, approver, and admin roles.
The public verification flow serves recipients of issued documents.

```text
Portal and public verification users
        |
      Caddy  (Azure VM)
        |
  React / Vite frontend ──→ FastAPI ──→ MySQL 8.4
                                         ↑
                               SQLAlchemy / Alembic
```

## Parts

| Part | Responsibility |
|---|---|
| React frontend | Romanian UI for requests, status, queue, appointments, FAQ, and verification. |
| FastAPI backend | Request workflows, notifications, deadlines, scholarship evaluation, document issuance, and booking. |
| MySQL 8.4 | The initial InnoDB schema is in [the schema diagram](../schema.md). SQLAlchemy defines the tables and Alembic manages migrations. |
| Docker Compose and Caddy | Container deployment and web entry point on the Azure VM. |
| GitHub Actions | Ledger lint and calendar unit tests run in slice 1a. The MySQL CI job is scheduled for slice 1b. |

## Planned data flows

1. A student submits a request using its configured form. The request moves through its approval workflow with full status history.
2. On document issuance, the system allocates a registration number within its type and year. The issued document has a public verification code.
3. Grade CSV data feeds scholarship evaluation and tie-break ranking. Students can see their eligibility explanation.
4. The secretariat uses the queue and bulk actions to process requests. Students use appointment slots to book counter visits.

## State and storage

| State | Where |
|---|---|
| Requests, workflows, history, and registration sequence | The initial schema defines these MySQL tables. Appointment storage belongs to a later unit. |
| Grade import and scholarship rule data | Stored rule representation and import schema await Q-006. |
| Generated PDFs | Storage and issuance lifecycle await Q-004. |
| Academic calendar | Sources and update process await Q-005. |

## Configuration and deployment

Slice 1a starts MySQL and runs Alembic as a one-shot backend service. See C-002 for database settings.
See [AGENTS.md](../../AGENTS.md) for the Compose and test commands. Azure release steps await Q-011.

## Boundaries

Portal roles are defined in D-014. Sign-in and concrete permissions await Q-002.
Public verification is required by D-007. Its response fields await Q-004.
The [contract ledger](CONTRACTS.md) defines interfaces as they become available.
