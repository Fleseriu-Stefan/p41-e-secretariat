# Open questions — P41 E-secretariat

<!-- graffino-agentic:begin v1 -->
> Unknowns. Work that depends on an open question is out of scope until it is
> answered. Only the user answers; an agent never answers by guessing. An agent may
> write a `Proposed answer` the evidence supports; the question stays
> `investigating` until the user confirms it.
> Answered entries stay, with the answer and date, and usually become a D- or PATTERN-.
<!-- graffino-agentic:end -->

## Index
- Q-001 · Request policy and workflow configuration
- Q-002 · Identity and permissions
- Q-003 · Notification delivery
- Q-004 · Document issuance and public verification
- Q-005 · Working-day calendar and cutoff rules
- Q-006 · Scholarship inputs, rules, and ranking
- Q-007 · Secretariat queue and appointments
- Q-008 · FAQ ownership and content
- Q-009 · App layout and verification commands
- Q-010 · UI design and screenshot command · _answered_
- Q-011 · Azure release setup

---

## Q-001 · Request policy and workflow configuration

- **Status:** open
- **Blocks:** Form fields, remaining validations, transitions, remaining approver assignments, and how changes affect submitted requests. Re-examination schedule source and ownership and the exact conditions that require a course sheet are open.
- **Who answers:** Project owner
- **Answer (interview):** D-037 and D-040 through D-043 record known approval and request rules.

## Q-002 · Identity and permissions

- **Status:** open
- **Blocks:** General account provisioning and the feature role-permission matrix.
- **Who answers:** Project owner
- **Answer (Unit 1):** Local sign-in, session and dashboard authorization rules are approved in D-021. General provisioning and the feature permission matrix are open.
- **Confirmed:** 2026-12-10

## Q-003 · Notification delivery

- **Status:** open
- **Blocks:** Events, recipients, and channels.
- **Who answers:** Project owner

## Q-004 · Document issuance and public verification

- **Status:** open
- **Blocks:** Number formatting, issuance and cancellation rules, PDF templates, and public response fields.
- **Who answers:** Project owner
- **Answer (Unit 1):** D-036 supersedes D-023 and fixes the registration year to the calendar year. Number formatting, issuance and cancellation policy, and public verification details are open.

## Q-005 · Working-day calendar and cutoff rules

- **Status:** open
- **Blocks:** Official academic-calendar inputs, institution-specific exclusions, cutoff times, and deadlines per request type.
- **Who answers:** Project owner
- **Answer (Unit 1):** Date arithmetic and Orthodox holidays are approved in D-024. Official academic-calendar sources, cutoff times, and deadlines per request type are open.

## Q-006 · Scholarship inputs, rules, and ranking

- **Status:** open
- **Blocks:** UMS CSV field definitions, import rules, eligibility thresholds, tie-break order, and explanation content.
- **Who answers:** Project owner
- **Answer (interview):** D-038, D-039, and D-042 record commission validation, first-year ranking, and the grades source. Tie-break order awaits the official ULBS scholarship regulation.

## Q-007 · Secretariat queue and appointments

- **Status:** open
- **Blocks:** Allowed bulk actions, behavior on partial failure, slot capacity, and booking and cancellation rules.
- **Who answers:** Project owner

## Q-008 · FAQ ownership and content

- **Status:** open
- **Blocks:** Who edits the FAQ and which answers to publish.
- **Who answers:** Project owner
- **Answer (interview):** D-044 establishes the initial FAQ topics.

## Q-009 · App layout and verification commands

- **Status:** open
- **Blocks:** App paths, dependencies, start and build commands, test entry point, runtime versions, and MySQL test setup.
- **Who answers:** Project owner
- **Answer (Unit 1):** The local runtime and test database are approved in D-020 and D-025. Verify the integrated application commands as later slices land.
- **Confirmed:** 2026-12-10

## Q-010 · UI design and screenshot command

- **Status:** answered 2026-12-11
- **Who answers:** Project owner
- **Answer:** The first login uses the approved light mock and CSS custom properties. Playwright captures it at 360×800 and 1440×900. See D-031 and the screenshot command in AGENTS.md.

## Q-011 · Azure release setup

- **Status:** open
- **Blocks:** Hostname, Compose service configuration, release process, access, and recovery.
- **Who answers:** Project owner
- **Answer (Azure deployment):** The owner identified the shared CompanyWatch VM and its Caddy ingress. The automatic release rules are in D-032 through D-034. Verify the Azure public IP allocation and approve the VM bootstrap before release.
