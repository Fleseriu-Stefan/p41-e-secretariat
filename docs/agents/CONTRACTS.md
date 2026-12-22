# Contracts — P41 E-secretariat

<!-- graffino-agentic:begin v1 -->
> Promises across a boundary. **Provided:** this repo owns the contract; the text
> lives here only. **Consumed:** a link to the provider's entry plus the fields this
> repo relies on. **External:** what we rely on from a third-party service.
> Changing a provided contract is a PROPOSAL (AGENTS.md → The gate) and the plan
> lists the consumers' files too. Status: `approved` · `proposed` · `superseded-by`.
<!-- graffino-agentic:end -->

## Index
- C-001 · Ledger linter CLI · provided
- C-002 · Local database environment · provided
- C-003 · Application security environment · provided
- C-004 · Health and identity API · provided
- C-005 · Request attachment storage environment · provided
- C-006 · Unit 3 request API · provided

---

## Provided

### C-001 · Ledger linter CLI

- **Status:** approved
- **Interface:** `python3 docs/agents/tools/ledger-lint.py` from the repository root.
- **Consumers:** GitHub Actions and contributors.
- **Shape:** Exit 0 when checks pass and exit 1 for ledger errors. Standard output reports errors and warnings.
- **Rules:** Use no arguments in CI. Use `--fix` to update ledger indexes locally.
- **Evidence:** `docs/agents/tools/ledger-lint.py` and `.github/workflows/ci.yml`.
- **Source:** code · confidence high
- **Confirmed:** 2026-12-10

### C-002 · Local database environment

- **Status:** approved
- **Interface:** Compose reads the root `.env` and passes database settings to the services.
- **Consumers:** `docker-compose.yml`, Alembic, and the backend database engine.
- **Shape:** `MYSQL_DATABASE` and `MYSQL_USER` default to `p41`. Compose requires `MYSQL_PASSWORD` and `MYSQL_ROOT_PASSWORD`. The backend uses `MYSQL_HOST` and `MYSQL_PORT`, defaulting to `db` and `3306`.
- **Rules:** Use the application database account for migrations. Only MySQL receives the root password.
- **Evidence:** `.env.example`, `docker-compose.yml`, and `backend/app/db.py`.
- **Source:** code · confidence high

### C-003 · Application security environment

- **Status:** approved
- **Interface:** Compose passes app settings from the root `.env` to FastAPI.
- **Consumers:** FastAPI startup and the local Compose backend service.
- **Shape:** `APP_ENV` defaults to `production`. `APP_ORIGIN`, `ADMIN_EMAIL`, and all four role passwords are required. Positive integer `LOGIN_ACCOUNT_LIMIT` and `LOGIN_IP_LIMIT` default to `5` and `50`, respectively.
- **Rules:** `COOKIE_SECURE` defaults to true. Use false only for HTTP on loopback in development. Production requires HTTPS. Both modes seed the configured admin and `student@example.invalid`, `secretary@example.invalid`, and `approver@example.invalid`.
- **Evidence:** `.env.example`, `docker-compose.yml`, and `backend/app/settings.py`.
- **Source:** code · confidence high

### C-004 · Health and identity API

- **Status:** approved
- **Interface:** `GET /api/health`, `POST /api/auth/login`, `GET /api/auth/me`, `POST /api/auth/logout`, and `GET /api/dashboard/{role}`.
- **Consumers:** Compose health check, pytest, sign-in in `frontend/src/main.tsx`, and administration in `frontend/src/AccountAdmin.tsx`.
- **Shape:** Health returns `200 {"status":"ok"}` or `503 {"status":"unavailable"}`. Login accepts JSON email and password. Login, me, and the dashboard return JSON role on HTTP 200. Logout returns HTTP 204.
- **Rules:** Login and logout require the configured Origin. Login sets an eight-hour `p41_session` cookie and logout clears it. Missing authentication or invalid credentials get HTTP 401. Wrong roles or origins get HTTP 403. A limit breach gets HTTP 429 with `Retry-After` in seconds.
- **Pilot enrollment:** `GET /api/admin/accounts` lists accounts. `POST /api/admin/accounts` creates an account and returns the generated temporary password once. `POST /api/admin/accounts/{account_id}/temporary-password` issues a new temporary password and revokes existing sessions. These endpoints require the admin role. A valid temporary password triggers HTTP 409 with `password_change_required` and creates no session. `POST /api/auth/change-temporary-password` consumes it with the replacement password and sets the normal session cookie. Both credential routes share rate limits and Origin checks.
- **Evidence:** `backend/app/main.py`, `backend/app/auth.py`, `backend/app/account_routes.py`, `backend/tests/test_auth.py`, and `backend/tests/test_pilot_accounts.py`.
- **Source:** code · confidence high

### C-005 · Request attachment storage environment

- **Status:** approved
- **Interface:** `AZURE_STORAGE_CONNECTION_STRING` and `AZURE_STORAGE_CONTAINER` configure the backend.
- **Consumers:** `backend/app/settings.py`, `backend/app/attachments.py`, local and production Compose, and the VM runbook.
- **Shape:** Production requires an HTTPS Shared Key connection string and the private `p41-request-files` container. Development Compose builds a local connection from `AZURITE_ACCOUNT_KEY` and advertises a loopback browser origin.
- **Rules:** Scope SAS links to one blob and read-only access for five minutes. Do not write connection values or SAS query strings to logs.
- **Evidence:** D-047.
- **Source:** user · confidence high

### C-006 · Unit 3 request API

- **Status:** approved
- **Interface:** Student profile and options, request types, exam schedule, request list, and request detail under `/api/student`. Staff queue, decisions, bulk approval, and exam maintenance under `/api/staff`. Attachment access under `/api/requests/{request_id}/attachments/{attachment_id}`.
- **Consumers:** React request portal and disposable MySQL integration tests.
- **Shape:** Submission is a form with a JSON `payload` and an optional `attachment` file. Request details include the submitted profile, fields, attachment metadata, and ordered events. A staff action sends the current event version. The download route returns a five-minute SAS URL after authorization.
- **Rules:** Student requests belong to the authenticated student. Secretary and approver actions follow the saved workflow. An approver can review a forwarded request. Mutations check Origin. Stale decisions and whole bulk selections fail with HTTP 409.
- **Evidence:** `backend/app/request_routes.py`, `backend/app/staff_routes.py`, `backend/tests/test_requests.py`, and `backend/tests/test_request_workflow.py`.
- **Source:** code · confidence high

## Consumed

See Q-001 through Q-008 for outstanding product details.

## External

### GitHub Actions · CI execution

- **Interface:** GitHub-hosted workflow on push and pull request events.
- **We rely on:** Checkout and an Ubuntu runner with Python 3.
- **Evidence:** `.github/workflows/ci.yml`.
- **Reference:** [GitHub's checkout action](https://github.com/actions/checkout).

### Dependency advisories

- **Interface:** pip-audit uses the PyPI advisory feed. The CI script looks up advisory severity through GitHub's global advisories endpoint.
- **We rely on:** High and critical findings fail the job. The output shows each advisory and reports missing severity as unknown.
- **Evidence:** `.github/scripts/audit_dependencies.py`.
- **Reference:** [pip-audit output options](https://github.com/pypa/pip-audit#usage) and [GitHub advisory API](https://docs.github.com/en/rest/security-advisories/global-advisories).

### Azure VM · planned hosting

- **Interface:** The student's existing Azure VM is the deployment target. See D-017.
- **We rely on:** The VM will run Docker Compose and Caddy.
- **Evidence:** `docs/agents/PROJECT-BRIEF.md:24`.
