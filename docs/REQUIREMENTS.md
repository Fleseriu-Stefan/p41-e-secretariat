# P41 requirements

Source: the official P41 project sheet (`docs/P41-FISA.md`), translated into English.
`TODO` indicates work still to implement, `PARTIAL` indicates that a listed part exists, and `OK` indicates the full row has code and named test evidence.
The Live proof column gives the CI step for verified technical requirements and the demonstration to perform for pending work.

## Functional requirements

| ID | Requirement | Status | Code (file:line) | Test (test name) | Live proof (URL or step) |
| --- | --- | --- | --- | --- | --- |
| MUST-01 | Catalog of request types with configurable fields, attachments, and validations, plus a workflow defining approvers, order, and deadline. | PARTIAL | `backend/app/models.py:32` (schema) | `test_initial_schema_can_be_recreated` | Pending. Configure a request type and submit it through its approval steps. |
| MUST-02 | Students submit requests, track submitted, in review, approved, rejected with a reason, and issued statuses, receive notifications, and see the full history. | PARTIAL | `backend/app/models.py:45`, `backend/app/models.py:58` (request and status-history schema) | `test_initial_schema_can_be_recreated` | Pending. Submit a request, change its status, and verify history and notification delivery. |
| MUST-03 | Generate certificates and decisions as PDFs from real templates, number them sequentially by document type and year, and verify authenticity on a public page using a verification code. | PARTIAL | `backend/app/document_numbers.py:8`, `backend/app/models.py:83` (allocator and document schema) | `test_twenty_writers_allocate_gap_free_numbers_on_first_use` | Pending. Issue a certificate and a decision, then verify both codes publicly. |
| MUST-04 | Calculate deadlines using the academic calendar and legal holidays, show when a request is overdue, and provide a delays report for the secretariat. | PARTIAL | `backend/app/working_days.py:7`, `backend/app/working_days.py:13` (calendar helpers) | `test_skips_supplied_holidays_and_closures_across_years`, `test_working_days_skip_easter_and_pentecost` | Pending. Show an overdue request and confirm it appears in the delays report. |
| MUST-05 | Import grades, credits, and averages from the school register CSV, apply scholarship rules, explain eligibility and required documents to students, and show rankings and thresholds to the secretariat. | PARTIAL | `backend/app/models.py:32` (rules JSON field) | `test_initial_schema_can_be_recreated` (schema only) | Pending. Import a CSV and compare the student explanation with the secretariat ranking. |
| MUST-06 | Provide the secretariat with a work queue, filters, bulk actions such as approving 30 certificates, and response templates. | TODO | — | — | Pending. Filter the queue and bulk-approve 30 requests with a response template. |
| MUST-07 | Offer counter appointment slots for requests that require an in-person visit. | TODO | — | — | Pending. Publish an appointment slot and book it as a student. |
| MUST-08 | Provide a searchable FAQ and support student, secretary, dean or approver, and admin roles. | PARTIAL | `backend/app/main.py:121` (role-protected dashboards) | `test_role_by_route_matrix` | Four role logins pass in the deploy smoke step. FAQ search remains pending. |

## Technical requirements

| ID | Requirement | Status | Code (file:line) | Test (test name) | Live proof (URL or step) |
| --- | --- | --- | --- | --- | --- |
| TECH-01 | Allocate sequential document numbers without gaps under concurrent generation. | OK | `backend/app/document_numbers.py:8`, `backend/app/models.py:72` | `test_twenty_writers_allocate_gap_free_numbers_on_first_use`, `test_failed_document_write_does_not_consume_number`, `test_rollback_of_first_allocation_and_independent_scopes` | CI step **Run pytest against a disposable Compose database** verifies 20 parallel MySQL registrations and rollback. |
| TECH-02 | Store eligibility rules as admin-editable JSON or table data and test hand-built cases with outstanding exams, partial credits, and equal averages. | PARTIAL | `backend/app/models.py:32` (rules JSON field) | `test_initial_schema_can_be_recreated` (schema only) | Pending. Edit a rule as admin and run the three fixture scenarios. |
| TECH-03 | Store generated documents and attachments in object storage, serve them only through signed URLs, and keep personal information out of public verification. | TODO | — | — | Pending. Verify signed access, URL expiry, and the public response fields. |
| TECH-04 | Implement a pure, tested working-day function that covers Orthodox Easter and academic breaks. | OK | `backend/app/working_days.py:7`, `backend/app/working_days.py:13` | `test_orthodox_easter_and_pentecost_dates_in_2026`, `test_working_days_skip_easter_and_pentecost`, `test_skips_supplied_holidays_and_closures_across_years` | CI step **Run pytest against a disposable Compose database** verifies supplied academic closures and Orthodox holiday dates. |

## Scholarship and request exceptions

| ID | Requirement | Status | Code (file:line) | Test (test name) | Live proof (URL or step) |
| --- | --- | --- | --- | --- | --- |
| TWIST-01 | Apply the minimum grade averages in the faculty's actual scholarship regulations. | TODO | — | — | Pending. Evaluate students on either side of the official thresholds. |
| TWIST-02 | Apply the eligibility conditions for students who passed all required courses. | TODO | — | — | Pending. Evaluate a case with an outstanding exam. |
| TWIST-03 | Apply the first-year exception that uses the admission average. | TODO | — | — | Pending. Evaluate a first-year applicant with an admission average. |
| TWIST-04 | Break equal averages by credits, then by the grade in the subject specified in the faculty regulations. | TODO | — | — | Pending. Demonstrate both tie-break stages. |
| TWIST-05 | Keep separate scholarship funds for social, merit, and performance categories. | TODO | — | — | Pending. Compare allocations across the three category budgets. |
| TWIST-06 | Enforce the applicable caps on the number of scholarships awarded. | TODO | — | — | Pending. Run a ranking with more qualifying students than available awards. |
| TWIST-07 | Implement the faculty's exact scholarship regulations and test ranking and tie-breaks against anonymized real cases. | TODO | — | — | Pending. Reproduce the expected rankings for anonymized cases. |
| TWIST-08 | Provide a complete explanation per student, including the actual and required credits when relevant. | TODO | — | — | Pending. Show an explanation such as 54 credits earned out of 60 required. |
| TWIST-09 | Let the secretariat correct an academic record and preserve a history of changes. | TODO | — | — | Pending. Correct an imported record and inspect its history. |
| TWIST-10 | Model the re-examination submission window as a configurable rule. | TODO | — | — | Pending. Submit inside and outside the configured window. |
| TWIST-11 | Model an extra supporting document for a purpose-specific certificate as a configurable rule. | TODO | — | — | Pending. Select the purpose and verify the extra attachment requirement. |

## Definition of Done

| ID | Requirement | Status | Code (file:line) | Test (test name) | Live proof (URL or step) |
| --- | --- | --- | --- | --- | --- |
| DONE-01 | Publish at least five real request types and record at least ten classmates submitting requests in `PILOT.md`. | TODO | — | — | Pending. Count the live request types and check the pilot submissions. |
| DONE-02 | Issue a certificate that matches the real form's fields and can be verified using its code. | PARTIAL | `backend/app/models.py:83` (verification code field) | `test_initial_schema_can_be_recreated` (schema only) | Pending. Compare the issued PDF with the form and check the public verification page. |
| DONE-03 | Test scholarship eligibility in at least eight scenarios, including a tie-break case. | TODO | — | — | Pending. Run the eligibility suite and count the distinct cases. |
| DONE-04 | Demonstrate concurrent document-number allocation with a test. | OK | `backend/app/document_numbers.py:8` | `test_twenty_writers_allocate_gap_free_numbers_on_first_use` | CI step **Run pytest against a disposable Compose database** verifies persisted registration numbers 1 through 20 under concurrent writes. |
| DONE-05 | Have the secretariat or interviewee validate the workflow and record feedback in `INTERVIEW.md`. | TODO | — | — | Pending. Review the workflow with the interviewee and capture their feedback. |

## Required human input

| ID | Requirement | Status | Code (file:line) | Test (test name) | Live proof (URL or step) |
| --- | --- | --- | --- | --- | --- |
| INPUT-01 | Interview the secretariat or a student who has submitted five requests. Record request types, forms, approvers, expected durations, and common errors in `INTERVIEW.md`. | TODO | — | — | Pending. Review the completed interview record. |
| INPUT-02 | Obtain the real student certificate, re-examination, and scholarship forms and the real scholarship regulations with criteria, thresholds, and documents. Record the sources in `FORMS.md`. | TODO | — | — | Pending. Check the source materials against `FORMS.md`. |
| INPUT-03 | Have at least ten classmates use the portal for a real or simulated request and document the pilot in `PILOT.md`. | TODO | — | — | Pending. Review the pilot record and confirm the participant count. |
