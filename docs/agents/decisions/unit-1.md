# Unit 1

## D-020 · Local application runtime

- **Status:** approved
- **Date:** 2026-12-10
- **Rule:** Use Python 3.12, Node 24, npm, and sync SQLAlchemy with PyMySQL. After one-time environment setup, Compose starts MySQL, FastAPI, and Vite. MySQL stays on the Compose network. Start FastAPI after migration and admin seed. Proxy browser API requests through Vite. Health reports database availability.
- **Why:** Use one local entry point and keep the browser on one origin.
- **Evidence:** Project owner's Unit 1 plan approval in chat, proposal A.
- **Source:** user · confidence high
- **Confirmed:** 2026-12-10

## D-021 · Local identity and server sessions

- **Status:** approved
- **Date:** 2026-12-10
- **Rule:** Use normalized email, Argon2id passwords, one role per user, and eight-hour opaque database sessions. Store only token digests. Use HttpOnly and SameSite=Lax cookies. Require Secure by default with an explicit localhost HTTP setting. Check browser origin on login and logout. Resolve roles on the server. Seed the admin once from environment settings. Preserve its password on restart and fail on an email collision with a different role.
- **Why:** Persist revocable sessions and enforce the four dashboard roles at the API boundary.
- **Evidence:** Project owner's Unit 1 plan approval in chat, proposal B.
- **Source:** user · confidence high
- **Confirmed:** 2026-12-10

## D-022 · Initial request database schema

- **Status:** approved
- **Date:** 2026-12-10
- **Rule:** Use Alembic to create users, students, request_types, requests, request_events, documents, doc_counters, holidays, and auth_sessions. Store request configuration in native JSON. Keep current status and its event history together in future transition transactions. Link documents to requests and store unique verification codes.
- **Why:** Establish the initial relational schema without deciding workflow-specific values.
- **Evidence:** Project owner's Unit 1 plan approval in chat, proposal C.
- **Source:** user · confidence high
- **Confirmed:** 2026-12-10

## D-023 · Transactional document number allocation

- **Status:** approved
- **Date:** 2026-12-10
- **Rule:** In the caller's transaction, upsert the per-type and per-year counter at zero, lock it with SELECT FOR UPDATE, then increment. Commit the counter and matching document together. Enforce uniqueness on type, year, and number. Keep committed numbers occupied.
- **Why:** Concurrent issuance and failed writes must preserve a gap-free sequence.
- **Evidence:** Project owner's Unit 1 plan approval in chat, proposal D.
- **Source:** user · confidence high
- **Confirmed:** 2026-12-10

## D-024 · Working-day calendar semantics

- **Status:** approved
- **Date:** 2026-12-10
- **Rule:** Use dates, count after the start, and skip weekends, supplied holidays, and academic closures. Zero returns the start date. Reject negative counts. Use python-dateutil to derive Orthodox Good Friday, Easter Sunday and Monday, and Pentecost Sunday and Monday.
- **Why:** Keep date calculation deterministic and let callers supply remaining calendar exclusions.
- **Evidence:** Project owner's Unit 1 plan approval in chat, proposal E.
- **Source:** user · confidence high
- **Confirmed:** 2026-12-10

## D-025 · Disposable MySQL in CI

- **Status:** approved
- **Date:** 2026-12-10
- **Rule:** Run pytest from backend/requirements-dev.txt against a disposable MySQL 8.4 Compose database and migrate it with Alembic. Fail CI on setup, migration, or test errors. Generate ephemeral credentials. Run ledger lint from the repository root.
- **Why:** The registration tests must exercise the same MySQL locking behavior used by the app.
- **Evidence:** Project owner's Unit 1 plan approval in chat, proposal F.
- **Source:** user · confidence high
- **Confirmed:** 2026-12-10

## D-026 · First UI baseline

- **Status:** superseded-by D-031
- **Date:** 2026-12-10
- **Rule:** Use a light theme, one login mock, and one shared dashboard mock whose content changes by role. Use CSS custom properties and capture Playwright screenshots at 360×800 and 1440×900.
- **Why:** Verify the lightweight Romanian UI at both supported review sizes.
- **Evidence:** Project owner's Unit 1 plan approval in chat, proposal G.
- **Source:** user · confidence high

## D-027 · MySQL login rate limiting

- **Status:** approved
- **Rule:** Store login attempt counters in MySQL with fifteen-minute windows. Default to five attempts per account and fifty per client IP. Read positive overrides from `LOGIN_ACCOUNT_LIMIT` and `LOGIN_IP_LIMIT`. Return HTTP 429 on excess.
- **Why:** Limits persist across processes and restarts. The faculty lab shares one public IP.
- **Evidence:** Project owner's Lab 2 checklist and pre-deploy updates. See `backend/app/rate_limits.py` and `backend/app/settings.py`.
- **Source:** user · confidence high

## D-028 · Environment-only account seeding

- **Status:** approved
- **Rule:** Seed one test account per role in development and production. Read all four seed passwords from the server environment and abort startup if any required secret is missing. Preserve existing password hashes across restarts.
- **Why:** The Lab 2 assessment needs all four test roles at the live URL.
- **Evidence:** Project owner's Lab 2 checklist and pre-deploy updates. See `backend/app/settings.py` and `backend/app/auth.py`.
- **Source:** user · confidence high

## D-029 · API browser security

- **Status:** approved
- **Rule:** Set an API content security policy with frame-ancestors and X-Content-Type-Options. Set HSTS in production. Allow credentialed CORS from the configured application origin.
- **Why:** The browser should restrict framing, MIME sniffing, and cross-origin access to the API.
- **Evidence:** Project owner's Lab 2 checklist and `backend/app/main.py`.
- **Source:** user · confidence high

## D-030 · Python dependency audit gate

- **Status:** approved
- **Rule:** Run pip-audit in CI and fail on high and critical vulnerabilities.
- **Why:** Known severe vulnerabilities in the backend dependencies must block CI.
- **Evidence:** Project owner's Lab 2 checklist and `.github/scripts/audit_dependencies.py`.
- **Source:** user · confidence high

## D-031 · First login delivery

- **Status:** approved
- **Date:** 2026-12-11
- **Rule:** Review one Romanian login mock in light mode with an inline signed-in state. Verify at 360×800 and 1440×900. Defer the dashboard mock.
- **Why:** The first public release needs a small sign-in interface for the Lab 2 checkpoint.
- **Evidence:** Project owner's combined login and Azure deployment plan approval.
- **Source:** user · confidence high
- **Confirmed:** 2026-12-11
