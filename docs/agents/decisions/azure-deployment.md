# Azure deployment

## D-032 · Shared Caddy ingress

- **Status:** approved
- **Date:** 2026-12-11
- **Rule:** Serve the P41 HTTPS site through CompanyWatch's existing Caddy and a shared Docker network. Trust forwarding headers only from the confirmed Caddy peer.
- **Why:** Both projects share the VM. The API needs the client address for accurate IP limits.
- **Evidence:** Project owner's combined login and Azure deployment plan approval.
- **Source:** user · confidence high
- **Confirmed:** 2026-12-11

## D-035 · P41 MySQL buffer pool on the shared VM

- **Status:** approved
- **Rule:** Set the P41 production InnoDB buffer pool to 256 MiB. Verify the effective value and available VM memory after startup.
- **Why:** The resized Azure VM has 4 GB RAM and also runs CompanyWatch.
- **Evidence:** Project owner's deployment instruction and `compose.prod.yaml`.
- **Source:** user · confidence high

## D-033 · Automatic release from main

- **Status:** approved
- **Date:** 2026-12-11
- **Rule:** After CI succeeds on a push to main, GitHub Actions uses a dedicated deploy key from GitHub Secrets to release the exact tested revision over SSH. Start it with Docker Compose and run `scripts/smoke.sh <url>`. A failed smoke check fails the deployment job.
- **Why:** Lab 2 requires automatic release with live verification.
- **Evidence:** Project owner's combined login and Azure deployment plan approval. The owner specified the deploy key, job gate, and smoke checks.
- **Source:** user · confidence high
- **Confirmed:** 2026-12-11

## D-034 · Live smoke checks and release recovery

- **Status:** approved
- **Date:** 2026-12-11
- **Rule:** Report PASS or FAIL for health, the login page, an unauthenticated protected route, and sign-in for all four roles. Keep credentials on the server. Document rollout and rollback in `docs/DEPLOY.md`. Retain the previous artifacts and Caddy configuration. Verify schema compatibility before an application rollback.
- **Why:** The live checks verify the Lab 2 acceptance criteria and give the operator a recovery path.
- **Evidence:** Project owner's combined login and Azure deployment plan approval.
- **Source:** user · confidence high
- **Confirmed:** 2026-12-11
