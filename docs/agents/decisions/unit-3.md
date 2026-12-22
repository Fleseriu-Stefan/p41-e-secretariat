# Unit 3

## D-046 · Admin-managed pilot accounts

- **Status:** approved
- **Date:** 2026-12-22
- **Rule:** An authenticated administrator can create a named account with an email and one portal role. Show the generated temporary password once and store only its hash. The password expires after seven days. Require replacement before creating a normal session, and consume the temporary password atomically on replacement. An administrator can issue a replacement temporary password, which invalidates all existing sessions for that account. The portal has no public registration.
- **Why:** The pilot needs individual accounts for at least ten students. Environment seeding remains available for the test accounts in D-028.
- **Evidence:** Project owner's Unit 3 approval.
- **Source:** user · confidence high
- **Confirmed:** 2026-12-22
