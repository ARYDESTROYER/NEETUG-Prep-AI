from __future__ import annotations

import hashlib
import hmac
import json
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from enum import Enum
from ipaddress import (
    IPv4Address,
    IPv4Interface,
    IPv4Network,
    IPv6Address,
    IPv6Interface,
    IPv6Network,
)
from typing import Any
from uuid import UUID

from django.core.checks import ERROR, run_checks
from django.db import connections, transaction
from django.db.migrations.executor import MigrationExecutor
from django.db.migrations.recorder import MigrationRecorder


class BackupIntegrityError(RuntimeError):
    """A restored database failed a content-free integrity check."""


BACKUP_MANIFEST_FORMAT_VERSION = 2
_ROW_FETCH_BATCH_SIZE = 2_000
_MINIMUM_FINGERPRINT_KEY_BYTES = 32


def _canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def _sha256_json(value: Any) -> str:
    return hashlib.sha256(_canonical_json(value).encode("utf-8")).hexdigest()


def _hmac_sha256_json(*, key: bytes, value: Any) -> str:
    if len(key) < _MINIMUM_FINGERPRINT_KEY_BYTES:
        raise BackupIntegrityError(
            "Backup row-value fingerprinting requires an ephemeral key of at least 32 bytes."
        )
    return hmac.new(key, _canonical_json(value).encode("utf-8"), hashlib.sha256).hexdigest()


def _normalize_schema_value(value: Any) -> Any:
    """Make database-introspection metadata deterministic and JSON serializable."""

    if value is None or isinstance(value, bool | int | float | str):
        return value
    if isinstance(value, bytes):
        return value.hex()
    if isinstance(value, dict):
        return {
            str(key): _normalize_schema_value(item)
            for key, item in sorted(value.items(), key=lambda pair: str(pair[0]))
        }
    if isinstance(value, list | tuple):
        return [_normalize_schema_value(item) for item in value]
    return str(value)


def _normalize_row_value(value: Any) -> Any:
    """Represent a database value exactly enough to hash without returning it."""

    if value is None:
        return ["null"]
    if isinstance(value, bool):
        return ["bool", value]
    if isinstance(value, int):
        return ["int", str(value)]
    if isinstance(value, float):
        return ["float", value.hex()]
    if isinstance(value, Decimal):
        decimal_tuple = value.as_tuple()
        return [
            "decimal",
            decimal_tuple.sign,
            list(decimal_tuple.digits),
            decimal_tuple.exponent,
        ]
    if isinstance(value, str):
        return ["str", value]
    if isinstance(value, bytes | bytearray | memoryview):
        return ["bytes", bytes(value).hex()]
    if isinstance(value, datetime):
        normalized = value
        if value.tzinfo is not None and value.utcoffset() is not None:
            normalized = value.astimezone(UTC)
        return ["datetime", normalized.isoformat(timespec="microseconds")]
    if isinstance(value, date):
        return ["date", value.isoformat()]
    if isinstance(value, time):
        return ["time", value.isoformat(timespec="microseconds")]
    if isinstance(value, timedelta):
        return ["timedelta", value.days, value.seconds, value.microseconds]
    if isinstance(value, UUID):
        return ["uuid", value.hex]
    if isinstance(
        value,
        IPv4Address | IPv4Interface | IPv4Network | IPv6Address | IPv6Interface | IPv6Network,
    ):
        return ["ip", str(value)]
    if isinstance(value, Enum):
        return [
            "enum",
            f"{type(value).__module__}.{type(value).__qualname__}",
            _normalize_row_value(value.value),
        ]
    if isinstance(value, dict):
        normalized_items = [
            [_normalize_row_value(key), _normalize_row_value(item)] for key, item in value.items()
        ]
        normalized_items.sort(key=_canonical_json)
        return ["mapping", normalized_items]
    if isinstance(value, list | tuple):
        return [
            "list" if isinstance(value, list) else "tuple",
            [_normalize_row_value(item) for item in value],
        ]

    # Psycopg range objects are not tuples, but expose a stable structural API.
    if all(hasattr(value, attribute) for attribute in ("lower", "upper", "bounds", "isempty")):
        return [
            "range",
            _normalize_row_value(value.lower),
            _normalize_row_value(value.upper),
            str(value.bounds),
            bool(value.isempty),
        ]

    value_type = f"{type(value).__module__}.{type(value).__qualname__}"
    if type(value).__str__ is object.__str__:
        raise BackupIntegrityError(
            f"Backup verification cannot deterministically hash database type {value_type}."
        )
    return ["database-adapter", value_type, str(value)]


def _table_row_values_sha256(
    *,
    connection: Any,
    cursor: Any,
    table_name: str,
    column_names: list[str],
    order_columns: list[str],
) -> str:
    """Hash rows in primary-key order without retaining or emitting row values."""

    quoted_table = connection.ops.quote_name(table_name)
    if not column_names or not order_columns:
        raise BackupIntegrityError(
            "Backup row-value fingerprinting requires a stable primary key on every table."
        )
    quoted_columns = ", ".join(connection.ops.quote_name(name) for name in column_names)
    quoted_order = ", ".join(connection.ops.quote_name(name) for name in order_columns)
    cursor.execute(
        f"SELECT {quoted_columns} FROM {quoted_table} ORDER BY {quoted_order}"  # nosec B608
    )
    table_digest = hashlib.sha256()
    table_digest.update(
        _canonical_json({"columns": column_names, "primary_key_order": order_columns}).encode(
            "utf-8"
        )
    )
    while rows := cursor.fetchmany(_ROW_FETCH_BATCH_SIZE):
        for row in rows:
            normalized_row = [
                [column_name, _normalize_row_value(value)]
                for column_name, value in zip(column_names, row, strict=True)
            ]
            table_digest.update(
                hashlib.sha256(_canonical_json(normalized_row).encode("utf-8")).digest()
            )
    return table_digest.hexdigest()


def _next_sequence_value(
    *,
    last_value: int,
    is_called: bool,
    increment: int,
    minimum: int,
    maximum: int,
    cycles: bool,
) -> int:
    """Calculate PostgreSQL's next sequence value without advancing the sequence."""

    if increment == 0 or minimum > maximum or not minimum <= last_value <= maximum:
        raise BackupIntegrityError("A PostgreSQL sequence has invalid bounds or state.")
    candidate = last_value + increment if is_called else last_value
    if minimum <= candidate <= maximum:
        return candidate
    if not cycles:
        raise BackupIntegrityError(
            "A PostgreSQL sequence cannot produce another value within its configured bounds."
        )
    return minimum if increment > 0 else maximum


def _postgresql_sequence_evidence(
    *,
    connection: Any,
    cursor: Any,
) -> tuple[int, int, str]:
    """Hash exact sequence state and prove owned sequences are ahead of stored keys."""

    if connection.vendor != "postgresql":
        return 0, 0, _sha256_json({})

    cursor.execute(
        """
        SELECT
            sequence.oid,
            sequence_namespace.nspname,
            sequence.relname,
            owner_namespace.nspname,
            owner.relname,
            owner_column.attname,
            settings.seqstart,
            settings.seqincrement,
            settings.seqmin,
            settings.seqmax,
            settings.seqcache,
            settings.seqcycle,
            settings.seqtypid::regtype::text,
            dependency.deptype
        FROM pg_class AS sequence
        JOIN pg_namespace AS sequence_namespace
          ON sequence_namespace.oid = sequence.relnamespace
        JOIN pg_sequence AS settings
          ON settings.seqrelid = sequence.oid
        LEFT JOIN pg_depend AS dependency
          ON dependency.classid = 'pg_class'::regclass
         AND dependency.objid = sequence.oid
         AND dependency.objsubid = 0
         AND dependency.refclassid = 'pg_class'::regclass
         AND dependency.deptype IN ('a', 'i')
        LEFT JOIN pg_class AS owner
          ON owner.oid = dependency.refobjid
        LEFT JOIN pg_namespace AS owner_namespace
          ON owner_namespace.oid = owner.relnamespace
        LEFT JOIN pg_attribute AS owner_column
          ON owner_column.attrelid = owner.oid
         AND owner_column.attnum = dependency.refobjsubid
        WHERE sequence.relkind = 'S'
          AND pg_table_is_visible(sequence.oid)
        ORDER BY sequence_namespace.nspname, sequence.relname
        """
    )
    sequence_rows = cursor.fetchall()
    sequence_states: dict[str, Any] = {}
    owned_sequences_verified = 0

    for sequence_row in sequence_rows:
        (
            _sequence_oid,
            sequence_schema,
            sequence_name,
            owner_schema,
            owner_table,
            owner_column,
            start_value,
            increment,
            minimum,
            maximum,
            cache_size,
            cycles,
            sequence_data_type,
            dependency_type,
        ) = sequence_row
        quoted_sequence = (
            f"{connection.ops.quote_name(sequence_schema)}."
            f"{connection.ops.quote_name(sequence_name)}"
        )
        cursor.execute(f"SELECT last_value, is_called FROM {quoted_sequence}")  # nosec B608
        current_state = cursor.fetchone()
        if current_state is None:
            raise BackupIntegrityError("A PostgreSQL sequence state could not be read.")
        last_value, is_called = int(current_state[0]), bool(current_state[1])
        next_value = _next_sequence_value(
            last_value=last_value,
            is_called=is_called,
            increment=int(increment),
            minimum=int(minimum),
            maximum=int(maximum),
            cycles=bool(cycles),
        )

        state_key = f"{sequence_schema}.{sequence_name}"
        sequence_states[state_key] = {
            "owner": [owner_schema, owner_table, owner_column, dependency_type],
            "settings": [
                int(start_value),
                int(increment),
                int(minimum),
                int(maximum),
                int(cache_size),
                bool(cycles),
                sequence_data_type,
            ],
            "current": [last_value, is_called, next_value],
        }

        if owner_schema is None or owner_table is None or owner_column is None:
            continue
        quoted_owner = (
            f"{connection.ops.quote_name(owner_schema)}.{connection.ops.quote_name(owner_table)}"
        )
        quoted_column = connection.ops.quote_name(owner_column)
        cursor.execute(
            f"SELECT MIN({quoted_column}), MAX({quoted_column}) FROM {quoted_owner}"  # nosec B608
        )
        extrema = cursor.fetchone()
        if extrema is None:
            raise BackupIntegrityError("An owned PostgreSQL sequence target could not be read.")
        minimum_stored, maximum_stored = extrema
        if int(increment) > 0 and maximum_stored is not None:
            if next_value <= int(maximum_stored):
                raise BackupIntegrityError(
                    "An owned PostgreSQL sequence is not ahead of its stored keys."
                )
        elif (
            int(increment) < 0 and minimum_stored is not None and next_value >= int(minimum_stored)
        ):
            raise BackupIntegrityError(
                "An owned PostgreSQL sequence is not behind its stored keys."
            )
        owned_sequences_verified += 1

    return len(sequence_rows), owned_sequences_verified, _sha256_json(sequence_states)


def safe_backup_manifest(*, fingerprint_key: bytes, using: str = "default") -> dict[str, Any]:
    """Return deterministic, content-free restore evidence without returning row content."""

    connection = connections[using]
    connection.ensure_connection()
    if connection.vendor == "postgresql" and connection.in_atomic_block:
        raise BackupIntegrityError(
            "PostgreSQL backup verification must start outside an existing transaction."
        )
    with transaction.atomic(using=using):
        with connection.cursor() as cursor:
            if connection.vendor == "postgresql":
                cursor.execute(
                    "SET TRANSACTION ISOLATION LEVEL SERIALIZABLE, READ ONLY, DEFERRABLE"
                )
            table_names = sorted(connection.introspection.table_names(cursor, include_views=False))
            row_counts: dict[str, int] = {}
            schema_metadata: dict[str, Any] = {}
            row_value_fingerprints: dict[str, str] = {}
            for table_name in table_names:
                quoted_table = connection.ops.quote_name(table_name)
                cursor.execute(f"SELECT COUNT(*) FROM {quoted_table}")  # nosec B608
                row = cursor.fetchone()
                row_counts[table_name] = int(row[0]) if row is not None else 0
                description = connection.introspection.get_table_description(
                    cursor,
                    table_name,
                )
                constraints = connection.introspection.get_constraints(cursor, table_name)
                primary_key_columns = next(
                    (
                        list(constraint["columns"])
                        for constraint in constraints.values()
                        if constraint.get("primary_key")
                    ),
                    [],
                )
                columns = [
                    {
                        "name": field.name,
                        "type_code": field.type_code,
                        "display_size": field.display_size,
                        "internal_size": field.internal_size,
                        "precision": field.precision,
                        "scale": field.scale,
                        "null_ok": field.null_ok,
                        "default": field.default,
                        "collation": field.collation,
                    }
                    for field in description
                ]
                row_value_fingerprints[table_name] = _table_row_values_sha256(
                    connection=connection,
                    cursor=cursor,
                    table_name=table_name,
                    column_names=[field.name for field in description],
                    order_columns=primary_key_columns,
                )
                schema_metadata[table_name] = _normalize_schema_value(
                    {
                        "columns": columns,
                        "constraints": constraints,
                        "sequences": connection.introspection.get_sequences(
                            cursor,
                            table_name,
                            table_fields=description,
                        ),
                    }
                )
            (
                sequence_count,
                owned_sequences_verified,
                sequence_state_sha256,
            ) = _postgresql_sequence_evidence(connection=connection, cursor=cursor)

        applied_migrations = sorted(
            f"{app_label}:{migration_name}"
            for app_label, migration_name in MigrationRecorder(connection).applied_migrations()
        )
        executor = MigrationExecutor(connection)
        migration_leafs = sorted(
            f"{app_label}:{migration_name}"
            for app_label, migration_name in executor.loader.graph.leaf_nodes()
        )
    return {
        "format_version": BACKUP_MANIFEST_FORMAT_VERSION,
        "database_engine": connection.settings_dict["ENGINE"],
        "applied_migration_count": len(applied_migrations),
        "applied_migrations_sha256": _sha256_json(applied_migrations),
        "migration_leafs": migration_leafs,
        "table_count": len(table_names),
        "table_names_sha256": _sha256_json(table_names),
        "schema_sha256": _sha256_json(schema_metadata),
        "row_counts": row_counts,
        "row_counts_sha256": _sha256_json(row_counts),
        "row_values_hmac_sha256": _hmac_sha256_json(
            key=fingerprint_key,
            value=row_value_fingerprints,
        ),
        "sequence_count": sequence_count,
        "owned_sequence_next_values_verified": owned_sequences_verified,
        "sequence_state_sha256": sequence_state_sha256,
    }


def verify_database_startup(*, using: str = "default") -> None:
    """Run the database, migration, and Django system checks needed after a restore."""

    connection = connections[using]
    try:
        connection.ensure_connection()
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            if cursor.fetchone() != (1,):
                raise BackupIntegrityError(
                    "The restored database did not answer its startup probe."
                )

        executor = MigrationExecutor(connection)
        pending = executor.migration_plan(executor.loader.graph.leaf_nodes())
        if pending:
            raise BackupIntegrityError(
                f"The restored database has {len(pending)} unapplied migration operation(s)."
            )
    except BackupIntegrityError:
        raise
    except Exception as exc:
        raise BackupIntegrityError(
            f"The restored database startup probe failed ({type(exc).__name__})."
        ) from exc

    findings = run_checks(databases=[using])
    error_ids = sorted(
        {str(finding.id or "checks.unknown") for finding in findings if finding.level >= ERROR}
    )
    if error_ids:
        raise BackupIntegrityError(
            "Django system checks failed for the restored database: " + ", ".join(error_ids)
        )


def serialize_safe_backup_manifest(manifest: dict[str, Any]) -> str:
    """Serialize a safe manifest deterministically for transport between containers."""

    return _canonical_json(manifest)
