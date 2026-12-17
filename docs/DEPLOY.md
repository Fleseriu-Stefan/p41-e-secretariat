# Deploy P41 on Azure

The public origin is `https://esecretariat-ulbs.duckdns.org`. CompanyWatch's Caddy owns ports 80 and 443 on `companywatch-sf.austriaeast.cloudapp.azure.com`. It serves P41 through the internal bridge `p41-edge`, which is managed outside P41 Compose. P41's Compose project is `p41`.

## One-time VM setup

1. Verify the public hostname resolves to the VM. Record free memory and the existing CompanyWatch health result.
2. Create and retain the shared network:

   ```bash
   sudo docker network create --internal --subnet 172.31.251.0/29 --ip-range 172.31.251.4/30 p41-edge
   sudo docker network connect --ip 172.31.251.2 p41-edge companywatch-live-caddy-1
   ```

3. Keep the approved `p41-edge` membership in CompanyWatch's `compose.prod.yaml` for future recreations. Back up the two CompanyWatch configuration files. Validate the new site config and reload the running Caddy:

   ```bash
   sudo docker exec companywatch-live-caddy-1 caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile
   sudo docker exec companywatch-live-caddy-1 caddy reload --config /etc/caddy/Caddyfile --adapter caddyfile
   ```

   The site passes `/api/*` to `p41-api:8000` and other requests to `p41-web:8080`. Preserve the source of the mounted Caddyfile. Check CompanyWatch again after reloading.
4. Put the root-owned checkout at `/opt/p41-e-secretariat`. Set `/etc/p41-e-secretariat/production.env` to mode `0600`. Use the names in `.env.example`, set `APP_ENV=production`, `COOKIE_SECURE=true`, and the exact HTTPS `APP_ORIGIN`. Set unique database and role passwords on the VM. Existing role passwords persist across restarts.
5. Install `deploy/p41-deploy-ssh` and `deploy/p41-release` as root-owned executable files under `/usr/local/sbin/`. Give the dedicated `p41-deploy` user sudo access to `/usr/local/sbin/p41-release` only. Restrict its SSH public key to the forced command `/usr/local/sbin/p41-deploy-ssh` with the OpenSSH `restrict` option.
6. Store the dedicated private key as `P41_DEPLOY_SSH_KEY` and the verified server host-key line as `P41_DEPLOY_KNOWN_HOSTS` in GitHub Actions secrets. Keep the existing administrator SSH identity separate.

## Automatic release

A push to `main` triggers deployment after ledger lint, MySQL pytest, dependency audit, and frontend verification succeed. The VM serializes releases, fetches `main`, and deploys the exact tested head. It skips revisions already superseded by a newer head. If a database exists, verify a backup before a release that changes the schema.

Revision `0003` preserves existing document identifiers and converts compatible registration history to the annual register. It stops before changing the schema when an existing year's numbers cannot form a gap-free sequence. Downgrade to `0002` requires each populated year to have a single document type with a gap-free sequence. If downgrade is blocked, follow the backup and write-pause procedure below.

The production Compose overlay removes the development port bindings. MySQL keeps its named volume and starts with a 256 MiB InnoDB buffer pool. The backend runs Alembic before starting FastAPI. The production frontend serves the built files on the private network.

The VM runs `scripts/smoke.sh <url>` with server-side credentials. It reports health, the login page, an unauthenticated protected route, and the four role logins. Any failure makes the job fail.

After startup, check `free -h` and the P41 containers with `docker stats --no-stream`. Query `@@innodb_buffer_pool_size` in P41 MySQL and expect `268435456`. Review the GitHub Actions results and CompanyWatch health.

## Recovery

Keep the previous release revision and Caddyfile backup. Review logs from the failed job and containers. Restore the previous app revision only when it supports the current schema. A schema restore requires a verified backup and a coordinated write pause. For a failed first release, withdraw the P41 site and reload Caddy while retaining the P41 volume for diagnosis.
