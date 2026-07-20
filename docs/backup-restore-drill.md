# Local PostgreSQL backup and restore drill

Status: implemented and exercised against the local PostgreSQL 17/pgvector stack
on 13 July 2026.

## Purpose and boundary

`make backup-restore-drill` proves that the current database can be exported
with the PostgreSQL custom archive format, restored into a separate database,
opened by the current Django code, and matched to the source using content-free
aggregate evidence.

This is a destructive test only for the randomly generated restore database. It
is read-only with respect to the configured source database. It is not an
off-site backup service, a point-in-time recovery system, or evidence that
production recovery-time and recovery-point objectives have been met.

## Safety invariants

The drill:

- reads the database name, role, and API connection URL from rendered Compose
  configuration;
- refuses to continue unless the configured PostgreSQL service is already
  running and ready;
- requires the API and database services to name the same source database;
- runs Django connectivity, migration-plan, and system checks before creating
  the archive;
- uses `pg_dump --format=custom --no-owner --no-privileges` with
  `--serializable-deferrable`;
- creates the dump and JSON manifest beneath a private temporary directory with
  directory mode `0700` and file mode `0600`;
- records the archive byte length and SHA-256 digest, then reads the manifest
  back and rehashes the archive before restore;
- accepts cleanup only for a generated name matching
  `neetpg_restore_drill_<12 hex characters>`;
- restores with `pg_restore --exit-on-error` into that separate database;
- runs the same Django startup checks against the restored database;
- compares applied-migration fingerprints, current migration leaves, table-name
  fingerprints, exact row counts, an ephemeral keyed fingerprint of every row
  value streamed in primary-key order, and exact PostgreSQL sequence state;
- requires every application table to have a stable primary key so row hashing
  stays bounded-memory and independent of physical heap order;
- calculates (without advancing) the next value of each visible sequence and
  proves every owned sequence is ahead of the keys stored in its target column;
- force-drops the disposable database in `finally`; and
- deletes the temporary dump and manifest instead of retaining or publishing
  them.

Commands are passed as fixed argument arrays without a shell. Database URLs are
redacted from reported command failures. Reports contain aggregate counts,
whole-database fingerprints, sequence counts, and the archive hash only. Row
values are normalized and HMACed with a random per-drill key in the private
verification process, then discarded. The key, row values, and per-table row
fingerprints are never emitted, preventing stable cross-run row-content
correlation. Reports contain no question text, answer material, source content,
learner row content, access token, or credential. The database URL and HMAC key
are passed to the child process through its environment, never command arguments.

## Run the drill

Start at least the local database service, or use the already-running complete
stack:

```bash
docker compose up -d db
make backup-restore-drill
```

The command exits nonzero before restore if migrations are pending, Django
checks fail, source counts, row values, or sequence state change while the dump
is taken, the archive is not PostgreSQL custom format, permissions are too
broad, the digest changes, restore reports an error, or the safe manifests do
not match.

The final JSON is intentionally safe to retain in an operator log. A successful
example reports:

```json
{
  "aggregate_rows_verified": 72488,
  "applied_migrations_verified": 54,
  "archive_format": "postgresql-custom",
  "owned_sequence_next_values_verified": 10,
  "restore_database_removed": true,
  "row_value_fingerprint_verified": true,
  "sequences_verified": 10,
  "source_database_modified": false,
  "status": "passed",
  "tables_verified": 64,
  "temporary_artifacts_removed": true
}
```

Archive byte length and SHA-256 are also emitted, but values vary between dumps.

## Failure and cleanup checks

The restore database is removed after both success and ordinary failure once its
creation succeeds. The private temporary directory is managed by Python's
temporary-directory context and is removed when the process exits normally or
raises. Like any process, it cannot guarantee cleanup after an uncatchable host
termination such as `SIGKILL` or a machine power loss. After such an event, an
operator can safely list—not blindly delete—possible remnants:

```bash
docker compose exec -T db psql -U neetprep -d postgres -Atc \
  "select datname from pg_database where datname like \
  'neetpg_restore_drill_%' order by datname;"
```

Investigate ownership and the interrupted run before manually removing any
result.

## Production work that remains

Before launch, deployment owners must separately define and test:

- encrypted automatic backups and encryption-key recovery;
- access-controlled off-site or cross-region retention;
- PostgreSQL point-in-time recovery and WAL retention;
- documented RPO/RTO targets and timed drills on production-scale copies;
- restoration of any future object/file storage in addition to PostgreSQL;
- audit logging, backup-failure alerts, legal retention, and secure deletion;
  and
- a recovery procedure that does not overwrite the primary database before
  validation and cutover.

Production backups contain student and licensed medical content and must never
be attached to CI runs, committed to Git, pasted into tickets or chat, or
retained in unencrypted developer storage.
