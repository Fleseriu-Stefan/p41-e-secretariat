# Patterns — P41 E-secretariat

<!-- graffino-agentic:begin v1 -->
> How we build things here. Copy only `approved` entries. `candidate` = seen once or
> not yet confirmed; agents add these freely. Promotion needs the user's OK.
<!-- graffino-agentic:end -->

## Index
- PATTERN-001 · Initialize a counter before locking it · candidate
- PATTERN-002 · Check register compatibility before MySQL DDL · candidate
- PATTERN-003 · Recheck credentials under the account lock · candidate

---

## PATTERN-001 · Initialize a counter before locking it

- **Status:** candidate
- **Use when:** Two transactions can be the first to write the same MySQL counter.
- **How:** Upsert the composite key, then select that existing row for update in the caller's transaction.
- **Example:** `backend/app/document_numbers.py` and the 20-writer case in `backend/tests/test_document_numbers.py`.
- **Why:** The unique key serializes initialization and the transaction keeps the increment with the registered document.
- **Source:** code · confidence high

## PATTERN-002 · Check register compatibility before MySQL DDL

- **Status:** candidate
- **Use when:** A migration changes the uniqueness scope of persistent identifiers on MySQL.
- **How:** Check persisted identifiers and counters against the new scope before DDL, and report the first incompatible scope.
- **Example:** `backend/alembic/versions/0003_shared_annual_register.py` checks whether each year can form a gap-free shared register.
- **Why:** MySQL DDL implicitly commits. Checking first lets an operator resolve incompatible history while the original schema is intact.
- **Source:** code · confidence high

## PATTERN-003 · Recheck credentials under the account lock

- **Status:** candidate
- **Use when:** Sign-in can race with password replacement or administrative session revocation.
- **How:** Verify the password, lock the account row, then check that the credential state still matches before opening or replacing a session. Revoke sessions in the same transaction that changes the credential.
- **Example:** `backend/app/auth.py`, `backend/app/account_routes.py`, and the concurrent first-login case in `backend/tests/test_pilot_accounts.py`.
- **Why:** A sign-in that verified the previous password cannot recreate a session after a reset.
- **Source:** code · confidence high
