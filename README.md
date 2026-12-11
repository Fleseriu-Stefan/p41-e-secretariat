# P41 E-secretariat

P41 E-secretariat is a Romanian-language request portal for the Faculty of Engineering at Lucian Blaga University of Sibiu (ULBS). The project aims to let students submit and track requests while the secretariat and approvers review them, issue numbered documents, and evaluate scholarship eligibility. The live checkpoint currently provides sign-in and a dashboard shell for each role.

[Open the live application](https://esecretariat-ulbs.duckdns.org)

## Stack

- Frontend — React, TypeScript, and Vite.
- Backend and database — FastAPI, SQLAlchemy, Alembic, and MySQL 8.4.
- Hosting — Docker Compose and Caddy on an Azure VM.
- Verification — GitHub Actions, pytest against MySQL, Playwright, ledger lint, ShellCheck, and pip-audit.

## Run locally in five minutes

With Docker running and Docker Compose available, clone the repository or open your existing checkout.

```bash
git clone https://github.com/Fleseriu-Stefan/p41-e-secretariat.git
cd p41-e-secretariat
test -f .env || cp .env.example .env
```

Open `.env` (see [the example](.env.example)) and set six distinct local passwords: `MYSQL_PASSWORD`, `MYSQL_ROOT_PASSWORD`, `ADMIN_PASSWORD`, `STUDENT_PASSWORD`, `SECRETARY_PASSWORD`, and `APPROVER_PASSWORD`. Keep the development defaults, including `APP_ORIGIN=http://localhost:5173`. Keep `.env` out of Git.

```bash
docker compose up
```

Compose starts MySQL, applies the Alembic migrations, seeds the configured accounts, and starts the backend and Vite. First startup may take longer while Docker downloads and builds the images.

- Sign in at [http://localhost:5173](http://localhost:5173) with the configured `ADMIN_EMAIL` and `ADMIN_PASSWORD`, or use `student@example.invalid`, `secretary@example.invalid`, or `approver@example.invalid` with the corresponding password from your local `.env`.
- Check [http://localhost:5173/api/health](http://localhost:5173/api/health) for `{"status":"ok"}`.
- Press Ctrl+C to stop the stack. Run `docker compose down` to remove its containers and keep the database volume.

## Architecture

```mermaid
flowchart LR
    Browser["Browser"]
    subgraph Local["Local Docker Compose"]
        Vite["Vite dev server"]
        LocalAPI["FastAPI and SQLAlchemy"]
        LocalDB[("MySQL 8.4")]
        Vite -->|API proxy| LocalAPI
        LocalAPI --> LocalDB
    end
    subgraph Azure["Azure VM"]
        Caddy["Caddy HTTPS ingress"]
        Web["Static React frontend"]
        API["FastAPI and SQLAlchemy"]
        DB[("MySQL 8.4")]
        Caddy -->|Static assets| Web
        Caddy -->|API requests| API
        API --> DB
    end
    Browser -->|localhost:5173| Vite
    Browser -->|HTTPS| Caddy
```

Alembic runs before FastAPI starts in both environments. GitHub Actions deploys the tested revision on `main` and runs smoke checks against the live URL. See the [database schema](docs/schema.md) and [deployment runbook](docs/DEPLOY.md).

## Project status

**Implemented**

- Romanian sign-in and validation, session-based login and logout, and dashboard shells for student, secretary, approver, and admin. FastAPI enforces role access and stores login rate limits in MySQL.
- Initial database schema, working-day calculation with Orthodox holidays, and gap-free document number allocation tested with 20 concurrent MySQL writers.
- Live HTTPS deployment with automated CI and smoke checks for health, access control, and the four test accounts.

**Pending**

- Configurable request forms and approval workflows, student submission and status history screens, and notifications.
- PDF issuance from real templates, private object storage with signed URLs, and public verification codes.
- Deadline integration with the faculty's academic calendar, overdue indicators, and reporting.
- Grade CSV import, scholarship eligibility rules and ranking, and per-student explanations.
- Secretariat work queue and bulk actions, counter appointments, and searchable FAQ.

See the [official P41 project sheet](docs/P41-FISA.md) and the [requirements matrix](docs/REQUIREMENTS.md) for scope and evidence.

## Personal variables

| Variable | Value |
| --- | --- |
| Faculty | Faculty of Engineering, ULBS |
| Study program | Multimedia Systems Engineering (Ingineria Sistemelor Multimedia) |
| Client | Secretariat of the Faculty of Engineering |
| Request types and approval workflows | To be confirmed by the interview |
| Scholarship rules | To be confirmed by the interview |
| Academic calendar for deadlines | To be confirmed by the interview |
