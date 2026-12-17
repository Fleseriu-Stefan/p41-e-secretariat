# Scholarship

## D-009 · Grades CSV import

- **Status:** superseded-by D-042
- **Date:** 2026-12-10
- **Rule:** Import grades from CSV for scholarship eligibility.
- **Why:** The brief names CSV as the input for grades.
- **Evidence:** `docs/agents/PROJECT-BRIEF.md:15`
- **Source:** user · confidence high

## D-010 · Scholarship rules as data

- **Status:** approved
- **Date:** 2026-12-10
- **Rule:** Store scholarship eligibility rules as data in JSON or relational tables.
- **Why:** Storing rules as data makes the active criteria explicit.
- **Evidence:** `docs/agents/PROJECT-BRIEF.md:15`
- **Source:** user · confidence high

## D-011 · Scholarship ranking and explanations

- **Status:** approved
- **Date:** 2026-12-10
- **Rule:** Rank students using tie-breaks and provide a per-student explanation.
- **Why:** Students need to understand their result.
- **Evidence:** `docs/agents/PROJECT-BRIEF.md:16`
- **Source:** user · confidence high

## D-038 · Scholarship commission validation

- **Status:** approved
- **Date:** 2026-12-17
- **Rule:** Compute scholarship eligibility and ranking in the application. The scholarship commission uses the approver role to validate the list and decide the beneficiaries.
- **Why:** The scholarship commission determines who receives a scholarship.
- **Evidence:** Interview answer 4 (INTERVIEW.md:19) for the commission. The project owner's plan approval defines the application and approver responsibilities.
- **Source:** user · confidence high
- **Confirmed:** 2026-12-17

## D-039 · First-year scholarship ranking

- **Status:** approved
- **Date:** 2026-12-17
- **Rule:** Rank first-year students by admission average in descending order. Track the tie-break order in Q-006.
- **Why:** The secretariat identifies the admission average as the first-year ranking criterion.
- **Evidence:** Interview answer 5 (INTERVIEW.md:22).
- **Source:** user · confidence high
- **Confirmed:** 2026-12-17

## D-042 · Grade import from UMS exports

- **Status:** approved
- **Date:** 2026-12-17
- **Rule:** Import grades for scholarship eligibility from a UMS export in CSV format. Track the file layout and import rules in Q-006.
- **Why:** UMS is the faculty's source for grade exports. The project owner selected CSV as the input format.
- **Evidence:** Interview answer 8 (INTERVIEW.md:31) identifies UMS as the grades source.
- **Source:** user (CSV format) · interview (UMS source) · confidence high
- **Confirmed:** 2026-12-17
