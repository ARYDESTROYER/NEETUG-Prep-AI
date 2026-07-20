from __future__ import annotations

import os
import secrets

from django.core.management.base import BaseCommand, CommandError, CommandParser

from common.backup_integrity import (
    BackupIntegrityError,
    safe_backup_manifest,
    serialize_safe_backup_manifest,
    verify_database_startup,
)


class Command(BaseCommand):
    help = (
        "Emit deterministic migration, schema, row-value, and sequence fingerprints for backup "
        "verification. The output never contains database row content."
    )

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument(
            "--verify-startup",
            action="store_true",
            help="Also require database connectivity, a complete migration graph, and system checks.",
        )

    def handle(self, *args, **options) -> None:
        try:
            encoded_key = os.environ.get("BACKUP_INTEGRITY_FINGERPRINT_KEY")
            fingerprint_key = bytes.fromhex(encoded_key) if encoded_key else secrets.token_bytes(32)
            if options["verify_startup"]:
                verify_database_startup()
            manifest = safe_backup_manifest(fingerprint_key=fingerprint_key)
        except (BackupIntegrityError, ValueError) as exc:
            if isinstance(exc, ValueError):
                raise CommandError("The backup fingerprint key must be valid hexadecimal.") from exc
            raise CommandError(str(exc)) from exc
        self.stdout.write(serialize_safe_backup_manifest(manifest))
