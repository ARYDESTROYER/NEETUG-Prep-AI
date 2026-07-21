from __future__ import annotations

from question_bank.management.commands.release_neetpg_local_catalogs import (
    Command as PinnedCatalogReleaseCommand,
)


class Command(PinnedCatalogReleaseCommand):
    help = (
        "Validate, review, and atomically release the exact pinned 2026-V2 and 2026-S1 "
        "NEET-PG catalogs (510 questions) for a governed pilot."
    )
