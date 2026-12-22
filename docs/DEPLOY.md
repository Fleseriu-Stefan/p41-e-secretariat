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

## Unit 3 pre-merge preparation

1. In Azure Storage, create the private Blob container `p41-request-files` in the account dedicated to P41 and disallow Blob anonymous access on that account. Require secure transfer, allow the dedicated account key, and make the Blob endpoint reachable by the pilot browsers. The application uses an HTTPS connection string with that key for uploads and service SAS issuance.
2. On the VM, use `sudoedit /etc/p41-e-secretariat/production.env`. Set the following values and keep the file root-owned with mode `0600`. Use a single-quoted value for the connection string because the release script sources this file. Keep the actual value out of terminal output and logs.

   ```dotenv
   AZURE_STORAGE_CONNECTION_STRING='<dedicated Azure Storage connection string>'
   AZURE_STORAGE_CONTAINER=p41-request-files
   ```

3. Make and verify a backup using the running production MySQL container before merging. Run the following in a root shell on the VM. The dump contains personal data and stays in the root-only backup directory. The verification restores it into a fresh database in the existing MySQL container and queries only metadata and counts.

   ```bash
   set -euo pipefail
   umask 077
   cd /opt/p41-e-secretariat
   install -d -m 0700 /var/backups/p41
   release_compose=(docker compose --env-file /etc/p41-e-secretariat/production.env -p p41 -f docker-compose.yml -f compose.prod.yaml)
   backup_stamp=$(date -u +%Y%m%dT%H%M%SZ)
   backup_path="/var/backups/p41/p41-${backup_stamp}.sql.gz"
   verify_database="p41_backup_verify_${backup_stamp}"
   "${release_compose[@]}" exec -T db sh -ec '
     export MYSQL_PWD="$MYSQL_ROOT_PASSWORD"
     exec mysqldump -uroot --single-transaction --no-tablespaces --set-gtid-purged=OFF        --routines --events --triggers "$MYSQL_DATABASE"
   ' | gzip -c > "${backup_path}.partial"
   gzip -t "${backup_path}.partial"
   mv "${backup_path}.partial" "$backup_path"
   sha256sum "$backup_path" > "${backup_path}.sha256"
   sha256sum -c "${backup_path}.sha256"

   backup_mysql() {
     "${release_compose[@]}" exec -T db sh -ec '
       export MYSQL_PWD="$MYSQL_ROOT_PASSWORD"
       exec mysql -uroot --batch "$@"
     ' sh "$@"
   }
   backup_mysql -e "CREATE DATABASE \`$verify_database\`"
   trap 'backup_mysql -e "DROP DATABASE \`$verify_database\`"' EXIT
   gzip -dc "$backup_path" | backup_mysql "$verify_database"
   backup_mysql "$verify_database" -e '
     SELECT version_num FROM alembic_version;
     SELECT COUNT(*) AS user_count FROM users;
     SELECT COUNT(*) AS request_count FROM requests;
     SELECT COUNT(*) AS registration_count FROM documents;
   '
   sha256sum -c "${backup_path}.sha256"
   ```

4. Verify Blob access from the VM with one temporary blob containing fictional data. Read it through a five-minute, single-blob, read-only SAS. Then make two unsigned GET requests, one without an `x-ms-version` header and one with a [current service version](https://learn.microsoft.com/en-us/rest/api/storageservices/versioning-for-the-azure-storage-services). Both unsigned requests must return 4xx without returning the blob's bytes. Record only the HTTP status and XML `<Code>` when present. Azure may omit the error code from the headers. The Unit 3 check returned `409 PublicAccessNotPermitted` without the version header and `401 NoAuthenticationInformation` with `2026-04-06`. The 409 confirms that anonymous access is disabled at the storage account. Delete the temporary blob and verify it is absent. Keep storage credentials and SAS URLs out of logs.

5. Keep the printed revision and checksum verification with the release record. Migration `0006` blocks downgrade while temporary passwords are present. Restore the verified pre-merge backup if rollback requires restoring the earlier schema. Confirm the restore and Blob checks succeeded before authorizing the merge. After deployment, verify the Blob container through an approved pilot account by uploading and downloading a fictional attachment. The local Azurite Compose override is absent from production.
