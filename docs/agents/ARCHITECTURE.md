# Architecture — P41 E-secretariat

<!-- graffino-agentic:begin v1 -->
> Keep this page current as the structure changes. The implementation is the evidence for deployed behavior.
<!-- graffino-agentic:end -->

## Overview

The local stack provides the MySQL schema and core functions, FastAPI identity and health endpoints, and the Romanian login page.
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
| React frontend | Romanian sign-in and signed-in role display. Vite proxies local `/api` calls to FastAPI. |
| FastAPI backend | Login, sessions, dashboard role authorization, health, and core deadline and numbering functions. |
| MySQL 8.4 | The initial InnoDB schema is in [the schema diagram](../schema.md). SQLAlchemy defines the tables and Alembic manages migrations. |
| Docker Compose and Caddy | Container deployment and web entry point on the Azure VM. |
| GitHub Actions | Ledger lint, pytest against MySQL 8.4, and pip-audit with a high and critical severity gate. |

## Planned data flows

1. A student submits a request using its configured form. The request moves through its approval workflow with full status history.
2. On document issuance, the system allocates a number in the shared calendar-year register. The issued document has a public verification code.
3. A UMS CSV export feeds scholarship eligibility and ranking. The scholarship commission validates the list through the approver role. Students can see their eligibility explanation.
4. The secretariat uses the queue and bulk actions to process requests. Students use appointment slots to book counter visits.

## State and storage

| State | Where |
|---|---|
| Requests, workflows, history, and registration sequence | The initial schema defines these MySQL tables. A request snapshots its workflow, form schema, and student profile. The exam date is part of submitted re-examination data. |
| Grade import and scholarship rule data | Stored rule representation and import schema await Q-006. |
| Request attachments | Private Azure Blob Storage, with Azurite in local Compose and CI. MySQL stores attachment metadata only. See D-047 and C-005. |
| Generated PDFs | Storage and issuance lifecycle await Q-004. |
| Academic calendar | Sources and update process await Q-005. |

## Configuration and deployment

Compose starts MySQL, applies Alembic, seeds the configured accounts, starts FastAPI, and launches Vite. See C-002 and C-003.
See [AGENTS.md](../../AGENTS.md) for the Compose and test commands. Azure release steps await Q-011.

## Boundaries

Portal roles are defined in D-037. FastAPI enforces the dashboard roles and stores session digests and login windows in MySQL. See C-004.
The local server uses the socket peer for IP limits. Proxy trust for deployment belongs to Unit 2.
Public verification is required by D-007. Its response fields await Q-004.
The [contract ledger](CONTRACTS.md) defines interfaces as they become available.
