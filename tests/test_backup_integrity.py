from __future__ import annotations

import json
import stat
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from enum import Enum
from io import StringIO
from ipaddress import IPv4Address, IPv4Interface, IPv4Network, IPv6Address
from types import SimpleNamespace
from uuid import UUID

import pytest
from django.core.management import call_command
from django.db import connection

from accounts.models import Learner
from common.backup_integrity import (
    BackupIntegrityError,
    _hmac_sha256_json,
    _next_sequence_value,
    _normalize_row_value,
    _normalize_schema_value,
    _postgresql_sequence_evidence,
    _table_row_values_sha256,
    safe_backup_manifest,
    serialize_safe_backup_manifest,
    verify_database_startup,
)
from ops import backup_restore_drill
from ops.backup_restore_drill import (
    DrillError,
    _failure_detail,
    assert_safe_manifests_match,
    generate_restore_database_name,
    make_private_directory,
    replace_database_name,
    sha256_file,
    validate_custom_archive,
    validate_private_artifact,
    write_private_json,
)

FINGERPRINT_KEY = b"focused-backup-integrity-test-key"


class _DatabaseEnum(Enum):
    REVIEWED = "reviewed"


class _DatabaseRange:
    lower = 1
    upper = 5
    bounds = "[)"
    isempty = False


class _StableAdapterValue:
    def __str__(self):
        return "stable-adapter-value"


class _SequenceCursor:
    def __init__(self, sequence_rows, single_rows):
        self.sequence_rows = sequence_rows
        self.single_rows = list(single_rows)
        self.statements = []

    def execute(self, statement):
        self.statements.append(statement)

    def fetchall(self):
        return self.sequence_rows

    def fetchone(self):
        return self.single_rows.pop(0)


def _sequence_row(
    *,
    name="question_id_seq",
    owner_schema="public",
    owner_table="question",
    owner_column="id",
    increment=1,
    minimum=1,
    maximum=1_000,
):
    return (
        101,
        "public",
        name,
        owner_schema,
        owner_table,
        owner_column,
        minimum,
        increment,
        minimum,
        maximum,
        1,
        False,
        "bigint",
        "a" if owner_table else None,
    )


@pytest.mark.postgresql
@pytest.mark.django_db(transaction=True)
def test_safe_manifest_is_deterministic_and_never_contains_row_content():
    private_marker = "private-learner-marker-must-not-leak"
    Learner.objects.create(onboarding_metadata={"private_note": private_marker})

    first = safe_backup_manifest(fingerprint_key=FINGERPRINT_KEY)
    second = safe_backup_manifest(fingerprint_key=FINGERPRINT_KEY)

    assert first == second
    assert first["format_version"] == 2
    assert first["row_counts"]["accounts_learner"] == 1
    assert first["applied_migration_count"] > 0
    assert len(first["schema_sha256"]) == 64
    assert len(first["row_counts_sha256"]) == 64
    assert len(first["row_values_hmac_sha256"]) == 64
    assert len(first["sequence_state_sha256"]) == 64
    assert "row_value_fingerprints" not in first
    assert private_marker not in json.dumps(first)


@pytest.mark.django_db(transaction=True)
def test_row_value_fingerprint_detects_same_count_mutation_without_disclosure():
    first_marker = "private-before-value-must-not-leak"
    second_marker = "private-after-value-must-not-leak"
    learner = Learner.objects.create(onboarding_metadata={"private_note": first_marker})
    before = safe_backup_manifest(fingerprint_key=FINGERPRINT_KEY)

    Learner.objects.filter(pk=learner.pk).update(
        onboarding_metadata={"private_note": second_marker}
    )
    after = safe_backup_manifest(fingerprint_key=FINGERPRINT_KEY)

    assert before["row_counts"] == after["row_counts"]
    assert before["row_values_hmac_sha256"] != after["row_values_hmac_sha256"]
    serialized = json.dumps({"before": before, "after": after})
    assert first_marker not in serialized
    assert second_marker not in serialized


def test_next_sequence_value_models_unused_called_wrapped_and_exhausted_states():
    assert (
        _next_sequence_value(
            last_value=10,
            is_called=False,
            increment=1,
            minimum=1,
            maximum=100,
            cycles=False,
        )
        == 10
    )
    assert (
        _next_sequence_value(
            last_value=10,
            is_called=True,
            increment=1,
            minimum=1,
            maximum=100,
            cycles=False,
        )
        == 11
    )
    assert (
        _next_sequence_value(
            last_value=100,
            is_called=True,
            increment=1,
            minimum=1,
            maximum=100,
            cycles=True,
        )
        == 1
    )
    assert (
        _next_sequence_value(
            last_value=-10,
            is_called=True,
            increment=-2,
            minimum=-20,
            maximum=-1,
            cycles=False,
        )
        == -12
    )
    with pytest.raises(BackupIntegrityError, match="cannot produce another value"):
        _next_sequence_value(
            last_value=100,
            is_called=True,
            increment=1,
            minimum=1,
            maximum=100,
            cycles=False,
        )


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, None),
        (True, True),
        (12, 12),
        (1.25, 1.25),
        ("reviewed", "reviewed"),
        (b"\x00\xff", "00ff"),
        (
            {2: (b"b",), 1: [b"a"]},
            {"1": ["61"], "2": ["62"]},
        ),
        (("a", 1), ["a", 1]),
        (_StableAdapterValue(), "stable-adapter-value"),
    ],
)
def test_schema_normalization_is_json_safe_and_deterministic(value, expected):
    assert _normalize_schema_value(value) == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, ["null"]),
        (True, ["bool", True]),
        (12, ["int", "12"]),
        (1.5, ["float", (1.5).hex()]),
        (Decimal("-12.30"), ["decimal", 1, [1, 2, 3, 0], -2]),
        ("reviewed", ["str", "reviewed"]),
        (b"\x00\xff", ["bytes", "00ff"]),
        (bytearray(b"ab"), ["bytes", "6162"]),
        (memoryview(b"cd"), ["bytes", "6364"]),
        (
            datetime(2026, 7, 13, 10, 30, 45, 123456),
            ["datetime", "2026-07-13T10:30:45.123456"],
        ),
        (
            datetime(2026, 7, 13, 16, 0, tzinfo=UTC),
            ["datetime", "2026-07-13T16:00:00.000000+00:00"],
        ),
        (date(2026, 7, 13), ["date", "2026-07-13"]),
        (time(10, 30, 45, 123456), ["time", "10:30:45.123456"]),
        (timedelta(days=2, seconds=3, microseconds=4), ["timedelta", 2, 3, 4]),
        (
            UUID("12345678-1234-5678-1234-567812345678"),
            ["uuid", "12345678123456781234567812345678"],
        ),
        (IPv4Address("192.0.2.1"), ["ip", "192.0.2.1"]),
        (IPv4Interface("192.0.2.1/24"), ["ip", "192.0.2.1/24"]),
        (IPv4Network("192.0.2.0/24"), ["ip", "192.0.2.0/24"]),
        (IPv6Address("2001:db8::1"), ["ip", "2001:db8::1"]),
        (
            _DatabaseEnum.REVIEWED,
            ["enum", f"{__name__}._DatabaseEnum", ["str", "reviewed"]],
        ),
        ([1, "a"], ["list", [["int", "1"], ["str", "a"]]]),
        ((1, "a"), ["tuple", [["int", "1"], ["str", "a"]]]),
        (
            _DatabaseRange(),
            ["range", ["int", "1"], ["int", "5"], "[)", False],
        ),
        (
            _StableAdapterValue(),
            [
                "database-adapter",
                f"{__name__}._StableAdapterValue",
                "stable-adapter-value",
            ],
        ),
    ],
)
def test_row_normalization_preserves_database_type_and_value(value, expected):
    assert _normalize_row_value(value) == expected


def test_row_mapping_normalization_is_independent_of_insertion_order():
    first = {"b": 2, "a": 1}
    second = {"a": 1, "b": 2}

    assert _normalize_row_value(first) == _normalize_row_value(second)
    assert _normalize_row_value(first)[0] == "mapping"


def test_row_normalization_fails_closed_for_non_deterministic_adapter_values():
    with pytest.raises(BackupIntegrityError, match="cannot deterministically hash database type"):
        _normalize_row_value(object())


def test_keyed_manifest_fingerprint_rejects_short_keys_and_is_deterministic():
    with pytest.raises(BackupIntegrityError, match="at least 32 bytes"):
        _hmac_sha256_json(key=b"too-short", value={"table": "digest"})

    first = _hmac_sha256_json(key=b"a" * 32, value={"table": "digest"})
    second = _hmac_sha256_json(key=b"a" * 32, value={"table": "digest"})
    other_key = _hmac_sha256_json(key=b"b" * 32, value={"table": "digest"})
    assert first == second
    assert first != other_key
    assert len(first) == 64


@pytest.mark.django_db(transaction=True)
def test_table_fingerprint_requires_columns_and_a_stable_primary_key():
    with connection.cursor() as cursor:
        with pytest.raises(BackupIntegrityError, match="stable primary key"):
            _table_row_values_sha256(
                connection=connection,
                cursor=cursor,
                table_name="accounts_learner",
                column_names=[],
                order_columns=["id"],
            )
        with pytest.raises(BackupIntegrityError, match="stable primary key"):
            _table_row_values_sha256(
                connection=connection,
                cursor=cursor,
                table_name="accounts_learner",
                column_names=["id"],
                order_columns=[],
            )


@pytest.mark.parametrize(
    "kwargs",
    [
        {
            "last_value": 1,
            "is_called": True,
            "increment": 0,
            "minimum": 1,
            "maximum": 10,
            "cycles": False,
        },
        {
            "last_value": 1,
            "is_called": True,
            "increment": 1,
            "minimum": 10,
            "maximum": 1,
            "cycles": False,
        },
        {
            "last_value": 11,
            "is_called": True,
            "increment": 1,
            "minimum": 1,
            "maximum": 10,
            "cycles": False,
        },
    ],
)
def test_next_sequence_value_rejects_invalid_sequence_state(kwargs):
    with pytest.raises(BackupIntegrityError, match="invalid bounds or state"):
        _next_sequence_value(**kwargs)


def test_next_sequence_value_wraps_descending_cycle_to_maximum():
    assert (
        _next_sequence_value(
            last_value=-10,
            is_called=True,
            increment=-1,
            minimum=-10,
            maximum=-1,
            cycles=True,
        )
        == -1
    )


@pytest.mark.django_db(transaction=True)
def test_non_postgresql_sequence_evidence_is_empty_and_content_free():
    if connection.vendor == "postgresql":
        pytest.skip("This branch applies only to databases without PostgreSQL sequences.")
    with connection.cursor() as cursor:
        sequence_count, owned_count, digest = _postgresql_sequence_evidence(
            connection=connection,
            cursor=cursor,
        )

    assert sequence_count == 0
    assert owned_count == 0
    assert len(digest) == 64


def test_postgresql_sequence_evidence_hashes_unowned_and_verifies_both_directions():
    connection_stub = SimpleNamespace(
        vendor="postgresql",
        ops=SimpleNamespace(quote_name=lambda value: f'"{value}"'),
    )
    cursor = _SequenceCursor(
        [
            _sequence_row(
                name="unowned_seq",
                owner_schema=None,
                owner_table=None,
                owner_column=None,
            ),
            _sequence_row(name="ascending_seq"),
            _sequence_row(
                name="descending_seq",
                increment=-1,
                minimum=-1_000,
                maximum=-1,
            ),
        ],
        [
            (5, True),
            (10, True),
            (1, 5),
            (-10, True),
            (-5, -1),
        ],
    )

    sequence_count, owned_count, digest = _postgresql_sequence_evidence(
        connection=connection_stub,
        cursor=cursor,
    )

    assert sequence_count == 3
    assert owned_count == 2
    assert len(digest) == 64
    assert any("ascending_seq" in statement for statement in cursor.statements)
    assert any('MIN("id"), MAX("id")' in statement for statement in cursor.statements)


def test_postgresql_sequence_evidence_fails_when_state_or_owned_target_cannot_be_read():
    connection_stub = SimpleNamespace(
        vendor="postgresql",
        ops=SimpleNamespace(quote_name=lambda value: f'"{value}"'),
    )
    missing_state = _SequenceCursor([_sequence_row()], [None])
    with pytest.raises(BackupIntegrityError, match="sequence state could not be read"):
        _postgresql_sequence_evidence(connection=connection_stub, cursor=missing_state)

    missing_target = _SequenceCursor([_sequence_row()], [(10, True), None])
    with pytest.raises(BackupIntegrityError, match="sequence target could not be read"):
        _postgresql_sequence_evidence(connection=connection_stub, cursor=missing_target)


@pytest.mark.parametrize(
    ("sequence_row", "single_rows", "message"),
    [
        (
            _sequence_row(name="ascending_behind"),
            [(10, True), (1, 11)],
            "not ahead of its stored keys",
        ),
        (
            _sequence_row(
                name="descending_behind",
                increment=-1,
                minimum=-1_000,
                maximum=-1,
            ),
            [(-10, True), (-11, -1)],
            "not behind its stored keys",
        ),
    ],
)
def test_postgresql_sequence_evidence_rejects_owned_sequence_collisions(
    sequence_row,
    single_rows,
    message,
):
    connection_stub = SimpleNamespace(
        vendor="postgresql",
        ops=SimpleNamespace(quote_name=lambda value: f'"{value}"'),
    )
    cursor = _SequenceCursor([sequence_row], single_rows)

    with pytest.raises(BackupIntegrityError, match=message):
        _postgresql_sequence_evidence(connection=connection_stub, cursor=cursor)


def test_safe_manifest_serialization_is_canonical_and_content_agnostic():
    assert serialize_safe_backup_manifest({"b": 2, "a": 1}) == '{"a":1,"b":2}'


@pytest.mark.django_db(transaction=True)
def test_table_fingerprint_streams_in_primary_key_order_and_preserves_repeated_payloads():
    first_table = connection.ops.quote_name("backup_hash_order_first")
    second_table = connection.ops.quote_name("backup_hash_order_second")
    try:
        with connection.cursor() as cursor:
            cursor.execute(f"CREATE TEMP TABLE {first_table} (id INTEGER PRIMARY KEY, value TEXT)")
            cursor.execute(f"CREATE TEMP TABLE {second_table} (id INTEGER PRIMARY KEY, value TEXT)")
            cursor.execute(f"INSERT INTO {first_table} VALUES (2, 'same'), (1, 'same')")
            cursor.execute(f"INSERT INTO {second_table} VALUES (1, 'same'), (2, 'same')")
            first = _table_row_values_sha256(
                connection=connection,
                cursor=cursor,
                table_name="backup_hash_order_first",
                column_names=["id", "value"],
                order_columns=["id"],
            )
            second = _table_row_values_sha256(
                connection=connection,
                cursor=cursor,
                table_name="backup_hash_order_second",
                column_names=["id", "value"],
                order_columns=["id"],
            )
            cursor.execute(f"INSERT INTO {second_table} VALUES (3, 'same')")
            repeated_payload = _table_row_values_sha256(
                connection=connection,
                cursor=cursor,
                table_name="backup_hash_order_second",
                column_names=["id", "value"],
                order_columns=["id"],
            )
        assert first == second
        assert repeated_payload != second
    finally:
        with connection.cursor() as cursor:
            cursor.execute(f"DROP TABLE IF EXISTS {first_table}")
            cursor.execute(f"DROP TABLE IF EXISTS {second_table}")


@pytest.mark.postgresql
@pytest.mark.django_db(transaction=True)
def test_postgresql_owned_sequence_behind_stored_keys_fails_closed():
    if connection.vendor != "postgresql":
        pytest.skip("PostgreSQL sequence catalogs are required for this regression.")

    table_name = "backup_integrity_sequence_probe"
    quoted_table = connection.ops.quote_name(table_name)
    try:
        with connection.cursor() as cursor:
            cursor.execute(f"CREATE TABLE {quoted_table} (id BIGSERIAL PRIMARY KEY)")  # nosec B608
            cursor.execute(f"INSERT INTO {quoted_table} DEFAULT VALUES")  # nosec B608
            cursor.execute(f"INSERT INTO {quoted_table} DEFAULT VALUES")  # nosec B608
            cursor.execute(
                "SELECT currval(pg_get_serial_sequence(%s, %s))",
                [table_name, "id"],
            )
            sequence_value_before = cursor.fetchone()[0]

        healthy_manifest = safe_backup_manifest(fingerprint_key=FINGERPRINT_KEY)
        assert healthy_manifest["owned_sequence_next_values_verified"] > 0
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT currval(pg_get_serial_sequence(%s, %s))",
                [table_name, "id"],
            )
            assert cursor.fetchone()[0] == sequence_value_before
            cursor.execute(f"INSERT INTO {quoted_table} (id) VALUES (10)")  # nosec B608

        with pytest.raises(BackupIntegrityError, match="not ahead of its stored keys"):
            safe_backup_manifest(fingerprint_key=FINGERPRINT_KEY)
    finally:
        with connection.cursor() as cursor:
            cursor.execute(f"DROP TABLE IF EXISTS {quoted_table} CASCADE")  # nosec B608


@pytest.mark.django_db(transaction=True)
def test_integrity_management_command_runs_startup_and_emits_only_safe_json():
    Learner.objects.create(onboarding_metadata={"private_note": "never-print-this"})
    output = StringIO()

    call_command("backup_integrity_manifest", verify_startup=True, stdout=output)

    manifest = json.loads(output.getvalue())
    assert manifest["row_counts"]["accounts_learner"] == 1
    assert "never-print-this" not in output.getvalue()
    verify_database_startup()


def test_private_archive_helpers_enforce_permissions_hash_and_custom_format(tmp_path):
    private = tmp_path / "private"
    make_private_directory(private)
    assert stat.S_IMODE(private.stat().st_mode) == 0o700

    archive = private / "database.dump"
    archive.write_bytes(b"PGDMP-safe-test-archive")
    archive.chmod(0o600)
    validate_private_artifact(archive)
    validate_custom_archive(archive)
    assert len(sha256_file(archive)) == 64

    manifest = private / "manifest.json"
    write_private_json(manifest, {"sha256": sha256_file(archive)})
    validate_private_artifact(manifest)
    assert stat.S_IMODE(manifest.stat().st_mode) == 0o600


def test_restore_database_names_and_urls_are_strictly_bounded():
    restore_database = generate_restore_database_name()
    restored_url = replace_database_name(
        "postgresql://user:password@db:5432/source?sslmode=disable",
        restore_database,
    )

    assert restored_url == (
        f"postgresql://user:password@db:5432/{restore_database}?sslmode=disable"
    )
    with pytest.raises(DrillError, match="safety boundary"):
        replace_database_name("postgresql://user:password@db:5432/source", "source")


def test_safe_manifest_mismatch_never_reports_database_content():
    source = {"row_counts": {"table": 1}, "private": "source-secret"}
    restored = {"row_counts": {"table": 2}, "private": "restored-secret"}

    with pytest.raises(DrillError) as exc_info:
        assert_safe_manifests_match(source, restored)

    message = str(exc_info.value)
    assert "source-secret" not in message
    assert "restored-secret" not in message


def test_subprocess_failure_detail_redacts_postgresql_urls():
    detail = _failure_detail(
        "connection failed for postgresql://learner:private-password@db:5432/source"
    )

    assert detail == "connection failed for DATABASE_URL=<redacted>"
    assert "private-password" not in detail


def test_database_url_and_fingerprint_key_are_not_put_in_process_arguments(monkeypatch):
    captured: dict[str, object] = {}

    def fake_run_text(arguments, *, cwd=backup_restore_drill.PROJECT_ROOT, environment=None):
        captured["arguments"] = list(arguments)
        captured["environment"] = dict(environment or {})
        return json.dumps({"format_version": 2})

    monkeypatch.setattr(backup_restore_drill, "run_text", fake_run_text)
    database_url = "postgresql://learner:private-password@db:5432/source"
    fingerprint_key = "ab" * 32

    backup_restore_drill.django_safe_manifest(
        ["docker", "compose"],
        app_service="api",
        database_url=database_url,
        fingerprint_key=fingerprint_key,
        verify_startup=False,
    )

    arguments = captured["arguments"]
    assert isinstance(arguments, list)
    assert database_url not in arguments
    assert fingerprint_key not in arguments
    assert "DATABASE_URL" in arguments
    assert "BACKUP_INTEGRITY_FINGERPRINT_KEY" in arguments
    assert captured["environment"] == {
        "DATABASE_URL": database_url,
        "BACKUP_INTEGRITY_FINGERPRINT_KEY": fingerprint_key,
    }
