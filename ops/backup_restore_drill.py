from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import secrets
import stat

# Fixed argv execution is required for the local Docker and PostgreSQL clients.
import subprocess  # nosec B404
import tempfile
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, BinaryIO
from urllib.parse import quote, unquote, urlsplit, urlunsplit

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RESTORE_DATABASE_PATTERN = re.compile(r"^neetpg_restore_drill_[0-9a-f]{12}$")
POSTGRES_CUSTOM_MAGIC = b"PGDMP"
POSTGRES_URL_PATTERN = re.compile(r"postgres(?:ql)?://[^\s\"']+", re.IGNORECASE)
SAFE_MANIFEST_FORMAT_VERSION = 2


class DrillError(RuntimeError):
    """The local restore drill could not prove a safe, equivalent restore."""


@dataclass(frozen=True)
class ComposeDatabaseConfig:
    source_database: str
    database_user: str
    source_database_url: str


def generate_restore_database_name() -> str:
    return f"neetpg_restore_drill_{secrets.token_hex(6)}"


def replace_database_name(database_url: str, database_name: str) -> str:
    if RESTORE_DATABASE_PATTERN.fullmatch(database_name) is None:
        raise DrillError("The generated restore database name failed its safety boundary.")
    parsed = urlsplit(database_url)
    if parsed.scheme not in {"postgres", "postgresql"} or not parsed.netloc:
        raise DrillError("The Compose API DATABASE_URL is not a PostgreSQL URL.")
    if not parsed.path or parsed.path == "/":
        raise DrillError("The Compose API DATABASE_URL does not name a source database.")
    return urlunsplit(
        (
            parsed.scheme,
            parsed.netloc,
            f"/{quote(database_name, safe='')}",
            parsed.query,
            parsed.fragment,
        )
    )


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def make_private_directory(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=False, mode=0o700)
    path.chmod(0o700)


def write_private_json(path: Path, payload: dict[str, Any]) -> None:
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    descriptor = os.open(path, flags, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, sort_keys=True, separators=(",", ":"))
        handle.write("\n")
    path.chmod(0o600)


def validate_private_artifact(path: Path) -> None:
    mode = stat.S_IMODE(path.stat().st_mode)
    if mode != 0o600:
        raise DrillError("A temporary backup artifact does not have mode 0600.")


def validate_custom_archive(path: Path) -> None:
    if path.stat().st_size <= len(POSTGRES_CUSTOM_MAGIC):
        raise DrillError("pg_dump produced an empty or truncated archive.")
    with path.open("rb") as handle:
        if handle.read(len(POSTGRES_CUSTOM_MAGIC)) != POSTGRES_CUSTOM_MAGIC:
            raise DrillError("pg_dump did not produce PostgreSQL custom format.")


def assert_safe_manifests_match(source: dict[str, Any], restored: dict[str, Any]) -> None:
    if source != restored:
        raise DrillError(
            "The restored database schema, row values, counts, or sequence state differ from "
            "the source snapshot."
        )


def _redact_command(arguments: Sequence[str]) -> str:
    return " ".join(
        "DATABASE_URL=<redacted>" if argument.startswith("DATABASE_URL=") else argument
        for argument in arguments
    )


def _failure_detail(stderr: str | bytes | None) -> str:
    if isinstance(stderr, bytes):
        stderr = stderr.decode("utf-8", errors="replace")
    final_line = (stderr or "").strip().splitlines()
    if not final_line:
        return "no diagnostic output"
    return POSTGRES_URL_PATTERN.sub(
        "DATABASE_URL=<redacted>",
        final_line[-1],
    )[:500]


def run_text(
    arguments: Sequence[str],
    *,
    cwd: Path = PROJECT_ROOT,
    environment: Mapping[str, str] | None = None,
) -> str:
    # Arguments are always passed as a list; shell execution is never used.
    process_environment = None
    if environment is not None:
        process_environment = os.environ.copy()
        process_environment.update(environment)
    result = subprocess.run(  # nosec B603
        list(arguments),
        cwd=cwd,
        env=process_environment,
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise DrillError(
            f"Command failed: {_redact_command(arguments)} ({_failure_detail(result.stderr)})."
        )
    return result.stdout


def run_binary_stdout(
    arguments: Sequence[str],
    *,
    destination: BinaryIO,
    cwd: Path = PROJECT_ROOT,
) -> None:
    # Arguments are always passed as a list; shell execution is never used.
    result = subprocess.run(  # nosec B603
        list(arguments),
        cwd=cwd,
        check=False,
        stdout=destination,
        stderr=subprocess.PIPE,
    )
    if result.returncode != 0:
        raise DrillError(
            f"Command failed: {_redact_command(arguments)} ({_failure_detail(result.stderr)})."
        )


def run_binary_stdin(
    arguments: Sequence[str],
    *,
    source: BinaryIO,
    cwd: Path = PROJECT_ROOT,
) -> None:
    # Arguments are always passed as a list; shell execution is never used.
    result = subprocess.run(  # nosec B603
        list(arguments),
        cwd=cwd,
        check=False,
        stdin=source,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    if result.returncode != 0:
        raise DrillError(
            f"Command failed: {_redact_command(arguments)} ({_failure_detail(result.stderr)})."
        )


def _service_environment(service: dict[str, Any]) -> dict[str, str]:
    environment = service.get("environment", {})
    if not isinstance(environment, dict):
        raise DrillError("Compose rendered an unsupported service environment structure.")
    return {str(key): str(value) for key, value in environment.items() if value is not None}


def load_compose_database_config(
    compose: Sequence[str],
    *,
    db_service: str,
    app_service: str,
) -> ComposeDatabaseConfig:
    try:
        rendered = json.loads(run_text([*compose, "config", "--format", "json"]))
        services = rendered["services"]
        db_environment = _service_environment(services[db_service])
        app_environment = _service_environment(services[app_service])
        source_database = db_environment["POSTGRES_DB"]
        database_user = db_environment["POSTGRES_USER"]
        source_database_url = app_environment["DATABASE_URL"]
    except (KeyError, TypeError, json.JSONDecodeError) as exc:
        raise DrillError("Compose does not expose the required local database settings.") from exc

    parsed_source = urlsplit(source_database_url)
    configured_database = unquote(parsed_source.path.lstrip("/"))
    if configured_database != source_database:
        raise DrillError("The API and PostgreSQL services do not agree on the source database.")
    if not source_database or not database_user or "\x00" in source_database + database_user:
        raise DrillError("Compose contains an invalid local database name or role.")
    return ComposeDatabaseConfig(
        source_database=source_database,
        database_user=database_user,
        source_database_url=source_database_url,
    )


def django_safe_manifest(
    compose: Sequence[str],
    *,
    app_service: str,
    database_url: str,
    fingerprint_key: str,
    verify_startup: bool,
) -> dict[str, Any]:
    arguments = [
        *compose,
        "run",
        "--rm",
        "--no-deps",
        "-T",
        "-e",
        "DATABASE_URL",
        "-e",
        "BACKUP_INTEGRITY_FINGERPRINT_KEY",
        app_service,
        "uv",
        "run",
        "--no-sync",
        "python",
        "manage.py",
        "backup_integrity_manifest",
    ]
    if verify_startup:
        arguments.append("--verify-startup")
    output = run_text(
        arguments,
        environment={
            "DATABASE_URL": database_url,
            "BACKUP_INTEGRITY_FINGERPRINT_KEY": fingerprint_key,
        },
    )
    try:
        manifest = json.loads(output)
    except json.JSONDecodeError as exc:
        raise DrillError("The Django integrity command returned an invalid safe manifest.") from exc
    if (
        not isinstance(manifest, dict)
        or manifest.get("format_version") != SAFE_MANIFEST_FORMAT_VERSION
    ):
        raise DrillError("The Django integrity command returned an unsupported safe manifest.")
    return manifest


def _create_archive(path: Path, arguments: Sequence[str]) -> None:
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    descriptor = os.open(path, flags, 0o600)
    with os.fdopen(descriptor, "wb") as handle:
        run_binary_stdout(arguments, destination=handle)
    path.chmod(0o600)


def run_drill(
    *,
    compose_file: Path,
    db_service: str = "db",
    app_service: str = "api",
) -> dict[str, Any]:
    compose = ["docker", "compose", "--file", str(compose_file.resolve())]
    config = load_compose_database_config(
        compose,
        db_service=db_service,
        app_service=app_service,
    )
    running_database = run_text(
        [*compose, "ps", "--status", "running", "--quiet", db_service]
    ).strip()
    if not running_database:
        raise DrillError("The Compose PostgreSQL service must be running before the drill.")
    run_text(
        [
            *compose,
            "exec",
            "-T",
            db_service,
            "pg_isready",
            "--username",
            config.database_user,
            "--dbname",
            config.source_database,
        ]
    )

    restore_database = generate_restore_database_name()
    if (
        RESTORE_DATABASE_PATTERN.fullmatch(restore_database) is None
        or restore_database == config.source_database
    ):
        raise DrillError("Refusing an unsafe disposable restore database name.")
    restored_database_url = replace_database_name(
        config.source_database_url,
        restore_database,
    )
    fingerprint_key = secrets.token_hex(32)

    summary: dict[str, Any] | None = None
    with tempfile.TemporaryDirectory(prefix="neetpg-backup-drill-") as temporary_root:
        private_directory = Path(temporary_root) / "private"
        make_private_directory(private_directory)
        archive_path = private_directory / "database.dump"
        manifest_path = private_directory / "manifest.json"

        source_before = django_safe_manifest(
            compose,
            app_service=app_service,
            database_url=config.source_database_url,
            fingerprint_key=fingerprint_key,
            verify_startup=True,
        )
        _create_archive(
            archive_path,
            [
                *compose,
                "exec",
                "-T",
                db_service,
                "pg_dump",
                "--username",
                config.database_user,
                "--dbname",
                config.source_database,
                "--format=custom",
                "--no-owner",
                "--no-privileges",
                "--serializable-deferrable",
            ],
        )
        validate_private_artifact(archive_path)
        validate_custom_archive(archive_path)
        source_after = django_safe_manifest(
            compose,
            app_service=app_service,
            database_url=config.source_database_url,
            fingerprint_key=fingerprint_key,
            verify_startup=False,
        )
        if source_before != source_after:
            raise DrillError(
                "Source integrity evidence changed during pg_dump; rerun the drill in a quiet "
                "window."
            )

        archive_sha256 = sha256_file(archive_path)
        archive_bytes = archive_path.stat().st_size
        manifest_payload: dict[str, Any] = {
            "format_version": SAFE_MANIFEST_FORMAT_VERSION,
            "archive": {
                "format": "postgresql-custom",
                "bytes": archive_bytes,
                "sha256": archive_sha256,
            },
            "source": source_before,
        }
        write_private_json(manifest_path, manifest_payload)
        validate_private_artifact(manifest_path)
        with manifest_path.open(encoding="utf-8") as handle:
            persisted_manifest = json.load(handle)
        if (
            persisted_manifest != manifest_payload
            or sha256_file(archive_path) != persisted_manifest["archive"]["sha256"]
        ):
            raise DrillError("The temporary archive manifest failed its SHA-256 verification.")

        with archive_path.open("rb") as archive:
            run_binary_stdin(
                [*compose, "exec", "-T", db_service, "pg_restore", "--list"],
                source=archive,
            )

        restore_created = False
        try:
            run_text(
                [
                    *compose,
                    "exec",
                    "-T",
                    db_service,
                    "createdb",
                    "--username",
                    config.database_user,
                    "--template=template0",
                    restore_database,
                ]
            )
            restore_created = True
            with archive_path.open("rb") as archive:
                run_binary_stdin(
                    [
                        *compose,
                        "exec",
                        "-T",
                        db_service,
                        "pg_restore",
                        "--username",
                        config.database_user,
                        "--dbname",
                        restore_database,
                        "--no-owner",
                        "--no-privileges",
                        "--exit-on-error",
                    ],
                    source=archive,
                )
            restored = django_safe_manifest(
                compose,
                app_service=app_service,
                database_url=restored_database_url,
                fingerprint_key=fingerprint_key,
                verify_startup=True,
            )
            assert_safe_manifests_match(source_before, restored)
            summary = {
                "status": "passed",
                "archive_format": "postgresql-custom",
                "archive_bytes": archive_bytes,
                "archive_sha256": archive_sha256,
                "applied_migrations_verified": source_before["applied_migration_count"],
                "tables_verified": source_before["table_count"],
                "aggregate_rows_verified": sum(source_before["row_counts"].values()),
                "row_value_fingerprint_verified": True,
                "sequences_verified": source_before["sequence_count"],
                "owned_sequence_next_values_verified": source_before[
                    "owned_sequence_next_values_verified"
                ],
                "source_database_modified": False,
                "restore_database_removed": True,
                "temporary_artifacts_removed": True,
            }
        finally:
            if restore_created:
                if RESTORE_DATABASE_PATTERN.fullmatch(restore_database) is None:
                    raise DrillError("Refusing to clean up an unsafe restore database name.")
                run_text(
                    [
                        *compose,
                        "exec",
                        "-T",
                        db_service,
                        "dropdb",
                        "--force",
                        "--if-exists",
                        "--username",
                        config.database_user,
                        restore_database,
                    ]
                )

    if summary is None:
        raise DrillError("The backup/restore drill did not produce a verification summary.")
    return summary


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Create a private temporary PostgreSQL custom-format dump, restore it into a "
            "random disposable database, compare content-free manifests, and remove both."
        )
    )
    parser.add_argument(
        "--compose-file",
        type=Path,
        default=PROJECT_ROOT / "compose.yaml",
        help="Compose file for the already-running local PostgreSQL stack.",
    )
    parser.add_argument("--db-service", default="db")
    parser.add_argument("--app-service", default="api")
    return parser


def main() -> int:
    arguments = build_parser().parse_args()
    try:
        summary = run_drill(
            compose_file=arguments.compose_file,
            db_service=arguments.db_service,
            app_service=arguments.app_service,
        )
    except (DrillError, OSError) as exc:
        print(json.dumps({"status": "failed", "detail": str(exc)}, sort_keys=True))
        return 1
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
