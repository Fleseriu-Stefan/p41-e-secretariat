# Requests

## D-001 · Supported request types

- **Status:** approved
- **Date:** 2026-12-10
- **Rule:** Support student certificates, re-examination, scholarships, credit equivalence, and card duplicates.
- **Why:** These are the request types in the project brief.
- **Evidence:** `docs/agents/PROJECT-BRIEF.md:9`
- **Source:** user · confidence high

## D-002 · Configurable request forms and workflows

- **Status:** approved
- **Date:** 2026-12-10
- **Rule:** Give each request type a configurable form and approval workflow.
- **Why:** The portal needs to support the different inputs and approvals of each request type.
- **Evidence:** `docs/agents/PROJECT-BRIEF.md:10`
- **Source:** user · confidence high
- **Confirmed:** 2026-12-10

## D-003 · Request tracking and history

- **Status:** approved
- **Date:** 2026-12-10
- **Rule:** Expose request status and preserve a full history of status changes.
- **Why:** Users need to track requests over time.
- **Evidence:** `docs/agents/PROJECT-BRIEF.md:11`
- **Source:** user · confidence high
- **Confirmed:** 2026-12-10

## D-004 · Request notifications

- **Status:** approved
- **Date:** 2026-12-10
- **Rule:** Send notifications about requests.
- **Why:** The brief requires notifications alongside status tracking.
- **Evidence:** `docs/agents/PROJECT-BRIEF.md:11`
- **Source:** user · confidence high

## D-012 · Secretariat queue and bulk actions

- **Status:** approved
- **Date:** 2026-12-10
- **Rule:** Provide a secretariat work queue with bulk actions.
- **Why:** The secretariat handles requests through a shared queue.
- **Evidence:** `docs/agents/PROJECT-BRIEF.md:17`
- **Source:** user · confidence high

## D-013 · Appointments and FAQ

- **Status:** approved
- **Date:** 2026-12-10
- **Rule:** Provide counter appointment slots and an FAQ.
- **Why:** Students need counter appointments and answers to common questions.
- **Evidence:** `docs/agents/PROJECT-BRIEF.md:17`
- **Source:** user · confidence high

## D-014 · Portal roles

- **Status:** superseded-by D-037
- **Date:** 2026-12-10
- **Rule:** Support student, secretary, approver (dean), and admin roles.
- **Why:** The brief distinguishes applicants, handlers, approvers, and administrators.
- **Evidence:** `docs/agents/PROJECT-BRIEF.md:18`
- **Source:** user · confidence high

## D-037 · Portal roles and workflow approvers

- **Status:** approved
- **Date:** 2026-12-17
- **Rule:** Support student, secretary, approver, and admin roles. The approver role represents the dean or the responsible commission according to the approval workflow.
- **Why:** The same application role supports the decision-makers identified for different workflows.
- **Evidence:** Interview answers 2, 4, and 7 (INTERVIEW.md:13, INTERVIEW.md:19, INTERVIEW.md:28).
- **Source:** user · confidence high
- **Confirmed:** 2026-12-17

## D-040 · Scheduled exam required for re-examination

- **Status:** approved
- **Date:** 2026-12-17
- **Rule:** Accept a re-examination request only when an exam date is scheduled for its selected discipline. Store this condition as a rule in the request type configuration.
- **Why:** The secretariat adds students to the examination list when the exam is scheduled.
- **Evidence:** Interview answer 6 (INTERVIEW.md:25).
- **Source:** user · confidence high
- **Confirmed:** 2026-12-17

## D-041 · Equivalence commission and conditional course sheet

- **Status:** approved
- **Date:** 2026-12-17
- **Rule:** Route credit equivalence to the equivalence commission through the approver role for review of the student's academic record. Require the course sheet (fișa disciplinei) as an attachment when the configured condition applies. The trigger cases are tracked in Q-001.
- **Why:** The commission bases its review on academic records and requests the course sheet in specific cases.
- **Evidence:** Interview answer 7 (INTERVIEW.md:28).
- **Source:** user · confidence high
- **Confirmed:** 2026-12-17

## D-043 · Student certificate availability and sign-off

- **Status:** approved
- **Date:** 2026-12-17
- **Rule:** Accept student certificate requests throughout the year and include the dean's sign-off in the approval workflow. Track deadline durations in Q-005.
- **Why:** The secretariat receives these requests year-round and the dean signs the certificates.
- **Evidence:** Interview answers 1 and 2 (INTERVIEW.md:10, INTERVIEW.md:13).
- **Source:** user · confidence high
- **Confirmed:** 2026-12-17

## D-044 · FAQ topics

- **Status:** approved
- **Date:** 2026-12-17
- **Rule:** Include general questions about academic standing and regulations in the FAQ. Track the specific content and ownership in Q-008.
- **Why:** The secretariat identifies these as the most frequent topics.
- **Evidence:** Interview answer 10 (INTERVIEW.md:37).
- **Source:** user · confidence high
- **Confirmed:** 2026-12-17

## D-045 · Physical submission of sensitive identifiers

- **Status:** approved
- **Date:** 2026-12-22
- **Rule:** The portal never solicits or accepts CNP, identity-card series or number, or bank-account details. Where a paper form calls for these details, render the read-only text „se completează la depunerea fizică”. Exclude them from online consent copy and accepted payloads. Reject unexpected fields without echoing their values. Keep identity and banking documents outside the attachment flow.
- **Why:** The source forms cover physical submission. The teaching portal needs only the data used in its online workflows.
- **Evidence:** Project owner's Unit 3 plan approval and `FORMS.md`.
- **Source:** user · confidence high
- **Confirmed:** 2026-12-22
