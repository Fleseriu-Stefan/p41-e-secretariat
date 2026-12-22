# AGENTS.md — P41 E-secretariat

<!-- graffino-agentic:begin v1 -->
## How we work here

**Before any work:** `git fetch --all --prune`, then `git pull --ff-only` when the branch tracks an upstream.
Stop on a non-fast-forward or on uncommitted changes you did not make.

**Always load** (indexes; open the entry, or its topic file, before you rely on it):
`docs/agents/DECISIONS.md`, `docs/agents/PATTERNS.md`,
`docs/agents/CONTRACTS.md`, `docs/agents/OPEN-QUESTIONS.md`, `CONTEXT.md`.

**Load on demand:**

| When | Load |
|---|---|
| You rely on an entry | the entry, or its topic file under `docs/agents/<kind>/` |
| Structural work | `docs/agents/ARCHITECTURE.md` |
| Old code or a past decision needs explaining | `docs/agents/DECISIONS-SUPERSEDED.md`, `PATTERNS-SUPERSEDED.md` (never obeyed) |
| Project scope | `docs/agents/PROJECT-BRIEF.md` |
| UI work | `docs/design/DESIGN.md`, `docs/design/registry.yaml` |

**Flow:** a change to more than a few lines, or one with a design choice, starts with
`/plan`. The approved plan runs with `/build`. Small fixes go straight to build, with
tests first where tests exist.

### The gate
Ask yourself: **does this change something already approved?**
- **Do, then report:** add a `candidate` pattern; add or answer an open question
  (only with an answer the user gave); write a `Proposed answer` the evidence
  supports (the question stays `investigating` until the user confirms it); fix a
  typo, link or moved path; code that follows the approved entries.
- **Propose and wait:** change, supersede or delete an `approved` pattern or
  decision; promote `candidate → approved`; add a decision; code that contradicts an
  entry. Use this shape, then stop:

```text
PROPOSAL: <add-decision | change | supersede | promote | delete>
- Existing: <ID and what it says, or "none">
- Proposed: <the new rule>
- Why now: <what changed>
- Impact: <files that follow the old rule>
- If approved: <old ID> → superseded-by <new ID> (kept, not deleted)
```
Before you propose, check `docs/agents/REJECTED.md`: never re-propose a rejected item
without new evidence. A rejected proposal is added there with the reason.

### Hard rules
- Build only from `approved` entries. Unanswered means out of scope: record a Q-,
  never invent a value, a requirement or a behaviour.
- Add nothing nobody asked for. Note it as a suggestion instead.
- Build the smallest change that meets the approved criteria, reusing existing code.
  A new abstraction, dependency, configuration option, extension point or broad
  refactor needs a concrete reason today. Never at the cost of tests or error handling.
- Tests first where the repo has tests. Never change what an existing test asserts
  to make code pass; an assertion you think is wrong goes to the user.
- Never write a secret, token, password or personal data into a file, commit or log.
- Never push, tag, release, or deploy without the user's go for that action.
- When you cite past work, label the intent: **replicate** (only for an `approved`
  pattern) or **for awareness only**. History is not a template.
- The code wins over any document. When they disagree, say so and fix the document.
- Report honestly: a failed check is reported with its output; a skipped step is
  named with its reason.

### Ledger rules
- IDs are one sequence per kind in this repo: `D-`, `PATTERN-`, `C-`, `Q-`. Never renumber.
- A provided contract (C-) lives here only; consumers link to it. Changing one is a
  PROPOSAL, and the plan names the consumer files too.
- Superseded entries stay (`status: superseded-by <ID>`) so old code stays explainable.
  Their index lines live in `DECISIONS-SUPERSEDED.md` / `PATTERNS-SUPERSEDED.md`, not
  in the always-loaded indexes; the lint (`--fix`) moves them.
- After any ledger change: `python3 docs/agents/tools/ledger-lint.py --fix` (next free
  ID: `--next D`). It must pass.
- **Confirmed:** when the user confirms an entry in a plan, set `- **Confirmed:** <date>`
  on it. Any edit to an entry removes its Confirmed line.
- A new reusable practice becomes a `candidate` pattern in the same session.
- A settled constraint becomes a decision PROPOSAL in the same session.
<!-- graffino-agentic:end -->

## 1. What this repo is

P41 E-secretariat is a solo student project for Web Avansat, year 3, round 2.
It is a request portal for the Faculty of Engineering at "Lucian Blaga" University of Sibiu.
It serves Multimedia Systems Engineering (Ingineria Sistemelor Multimedia).
The roles are student, secretary, approver (dean), and admin.

## 2. Stack and commands

React, TypeScript, Vite, FastAPI, MySQL 8.4, SQLAlchemy, Alembic, Docker Compose, and Caddy.

| Check | Command or status |
|---|---|
| Ledger lint | `python3 docs/agents/tools/ledger-lint.py` |
| Local app | Fill the root `.env` from `.env.example` and generate a local Azurite key with `openssl rand -base64 48`. Then run `docker compose up --build`. Visit `http://localhost:5173`. |
| Health | `curl --fail http://localhost:5173/api/health` |
| Tests | Use the disposable MySQL procedure below. |
| Dependency audit | With pip-audit installed, run `python .github/scripts/audit_dependencies.py backend/requirements-dev.txt`. |
| Frontend build and type-check | From `frontend/` with Node 24, run `npm ci` and `npm run build`. |
| Browser tests and screenshots | From `frontend/`, run `npx playwright install chromium` and `P41_SCREENSHOT_DIR=../docs/design/screens npm test`. |

Use a separate Compose project and a database name ending in `_test` for pytest.
With the root `.env` populated, run the following in a fresh shell.

```bash
export COMPOSE_PROJECT_NAME=p41-local-tests MYSQL_DATABASE=p41_local_test
export AZURITE_ACCOUNT_KEY=$(openssl rand -base64 48) APP_ENV=development AZURITE_PORT=0
docker compose up -d --wait db azurite
docker compose run --build --rm --no-deps backend sh -ec 'python -m pip install -r requirements-dev.txt && python -m pytest'
docker compose down --volumes
```

The final command removes the disposable project's database volume.

Run `P41_TEST_URL=http://localhost:5173 npm run test:live` from `frontend/` against the local Compose stack. Supply the seed settings in the test process environment.

## 3. Layout

- `.claude/` holds the plan and build skills and the planner and builder agents.
- `.github/workflows/` holds GitHub Actions CI.
- `backend/` holds SQLAlchemy tables, Alembic revisions, core functions, and tests.
- `frontend/` holds the Romanian login page, Vite proxy, and Playwright tests.
- `docs/schema.md` diagrams the MySQL schema.
- `docs/agents/` holds the project brief, architecture, ledger, and linter.
- `docs/design/` holds UI rules, the registry, mocks, and screenshots.

## 4. Rules for this repo

- Write user-facing text in Romanian and code and documentation in English. See D-019.
- Record contract details as interfaces are implemented. Use the brief to check scope.

## 5. Release

The default branch is `main`. The project targets the student's existing Azure VM.
Approved merges to `main` trigger production deployment after CI succeeds. See [the deployment runbook](docs/DEPLOY.md).

## 6. Definition of done

- Ledger lint passes.
- Run pytest and the build and type checks once their entry points exist.
- For UI changes, capture and compare screenshots as specified in the design rules.
- Record new practices as candidate patterns and unresolved requirements as open questions.
