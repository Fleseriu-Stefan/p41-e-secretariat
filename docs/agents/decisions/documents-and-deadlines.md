# Documents and deadlines

## D-005 · PDF issuance

- **Status:** approved
- **Date:** 2026-12-10
- **Rule:** Generate certificates and decisions as PDF documents.
- **Why:** These are the two document kinds the brief names for generation.
- **Evidence:** `docs/agents/PROJECT-BRIEF.md:12`
- **Source:** user · confidence high
- **Confirmed:** 2026-12-10

## D-006 · Gap-free document registration

- **Status:** superseded-by D-036
- **Date:** 2026-12-10
- **Rule:** Allocate sequential registration numbers per document type and registration year. Keep the sequence gap-free under concurrent issuance.
- **Why:** The registry requires a continuous sequence in each scope despite concurrent issuance.
- **Evidence:** `docs/agents/PROJECT-BRIEF.md:12–13`
- **Source:** user · confidence high

## D-007 · Public document verification

- **Status:** approved
- **Date:** 2026-12-10
- **Rule:** Issue a public verification code for each generated document.
- **Why:** Recipients need a way to verify a document publicly.
- **Evidence:** `docs/agents/PROJECT-BRIEF.md:13`
- **Source:** user · confidence high
- **Confirmed:** 2026-12-10

## D-008 · Working-day deadlines

- **Status:** approved
- **Date:** 2026-12-10
- **Rule:** Count working days using the academic calendar and Romanian legal holidays, including Orthodox Easter.
- **Why:** The brief uses working days as the unit for deadlines.
- **Evidence:** `docs/agents/PROJECT-BRIEF.md:14`
- **Source:** user · confidence high
- **Confirmed:** 2026-12-10

## D-036 · Shared calendar-year document register

- **Status:** approved
- **Date:** 2026-12-17
- **Rule:** Use one register for all document types. Allocate sequential numbers starting at 1 each calendar year. In the caller's transaction, upsert the year counter at zero, lock it with SELECT FOR UPDATE, then increment. Commit the counter and matching document together. Enforce uniqueness on year and number and keep committed numbers occupied.
- **Why:** The secretariat uses one register and restarts numbering each calendar year. Concurrent issuance must preserve a gap-free sequence.
- **Evidence:** Interview answer 3 (INTERVIEW.md:16) and the project owner's confirmation of the all-type scope.
- **Source:** user · confidence high
- **Confirmed:** 2026-12-17
