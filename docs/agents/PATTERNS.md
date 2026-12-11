# Patterns — P41 E-secretariat

<!-- graffino-agentic:begin v1 -->
> How we build things here. Copy only `approved` entries. `candidate` = seen once or
> not yet confirmed; agents add these freely. Promotion needs the user's OK.
<!-- graffino-agentic:end -->

## Index
- PATTERN-001 · Initialize a counter before locking it · candidate

---

## PATTERN-001 · Initialize a counter before locking it

- **Status:** candidate
- **Use when:** Two transactions can be the first to write the same MySQL counter.
- **How:** Upsert the composite key, then select that existing row for update in the caller's transaction.
- **Example:** `backend/app/document_numbers.py` and the 20-writer case in `backend/tests/test_document_numbers.py`.
- **Why:** The unique key serializes initialization and the transaction keeps the increment with the registered document.
- **Source:** code · confidence high
