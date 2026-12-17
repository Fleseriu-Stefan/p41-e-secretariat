# Project brief

P41 E-secretariat is a solo student project for Web Avansat, year 3, round 2.
It serves the secretariat of the Faculty of Engineering at "Lucian Blaga" University of Sibiu (ULBS).
The study program is Multimedia Systems Engineering (Ingineria Sistemelor Multimedia).

## Product requirements

- Support student certificates, re-examination, scholarships, credit equivalence, and card duplicates.
- Give request types configurable forms and approval workflows.
- Let users track request status and its full history. Send notifications.
- Generate PDF certificates and decisions with sequential numbers in the shared register for each calendar year (D-036).
- Keep registration numbers gap-free under concurrent issuance and provide a public verification code.
- Count deadlines in working days using the academic calendar and Romanian legal holidays, including Orthodox Easter.
- Import grades from a UMS CSV export (D-042) and store scholarship eligibility rules as data (JSON or relational tables).
- Rank students with tie-breaks and show each student an explanation.
- Provide a secretariat work queue with bulk actions, counter appointment slots, and an FAQ.
- Support student, secretary, approver, and admin roles. The approver represents the dean or the responsible commission for the workflow (D-037).

## Technology and delivery

- Use React, TypeScript, and Vite for the frontend.
- Use FastAPI, MySQL 8.4, SQLAlchemy, and Alembic for the backend and database.
- Use Docker Compose and Caddy on the student's existing Azure VM.
- Use pytest for tests. Run tests and the ledger linter in GitHub Actions.
- Write the UI in Romanian and the docs and code in English.

Source: project brief supplied by the student on 2026-12-10, updated to reflect the approved decisions cited above.
