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

## Consumed

Application contracts await implementation. See Q-001 through Q-008 for the outstanding product details.

## External

### GitHub Actions · CI execution

- **Interface:** GitHub-hosted workflow on push and pull request events.
- **We rely on:** Checkout and an Ubuntu runner with Python 3.
- **Evidence:** `.github/workflows/ci.yml`.
- **Reference:** [GitHub's checkout action](https://github.com/actions/checkout).

### Azure VM · planned hosting

- **Interface:** The student's existing Azure VM is the deployment target. See D-017.
- **We rely on:** The VM will run Docker Compose and Caddy.
- **Evidence:** `docs/agents/PROJECT-BRIEF.md:24`.
