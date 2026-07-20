from __future__ import annotations

from django.db import migrations
from django.db.models import Q

PENDING = "PENDING"
LOCKED_NON_SERVING_STATUSES = ("RETIRED", "QUARANTINED")


def quarantine_pre_v2_reviewed_items(apps, schema_editor) -> None:
    """Fail closed after v2 adds classification and evidence to the review target.

    Fingerprints and append-only decisions created before 0016/0017 did not bind the newly
    added fields. Preserve that history exactly, but remove every reviewed or serving version
    from service and require editors to create and review a new revision.
    """

    item_version = apps.get_model("question_bank", "ItemVersion")
    review_decision = apps.get_model("question_bank", "ContentReviewDecision")
    database = schema_editor.connection.alias
    decision_targets = (
        review_decision.objects.using(database)
        .filter(item_version_id__isnull=False)
        .values("item_version_id")
    )
    affected = item_version.objects.using(database).filter(
        Q(status__in=("FIELD_TEST", "OPERATIONAL"))
        | Q(review_target_fingerprint__gt="")
        | Q(pk__in=decision_targets)
        | ~Q(medical_review_status=PENDING)
        | ~Q(item_writing_review_status=PENDING)
        | ~Q(source_review_status=PENDING)
        | ~Q(rights_review_status=PENDING)
        | Q(medical_reviewer__gt="")
        | Q(item_writing_reviewer__gt="")
        | Q(source_reviewer__gt="")
        | Q(rights_reviewer__gt="")
        | Q(medical_reviewed_at__isnull=False)
        | Q(item_writing_reviewed_at__isnull=False)
        | Q(source_reviewed_at__isnull=False)
        | Q(rights_reviewed_at__isnull=False)
    )

    affected.exclude(status__in=LOCKED_NON_SERVING_STATUSES).update(
        status="QUARANTINED",
        is_current=False,
    )
    # Retired/quarantined history stays in its existing lifecycle state; only an incoherent
    # current pointer is removed.
    affected.filter(
        status__in=LOCKED_NON_SERVING_STATUSES,
        is_current=True,
    ).update(is_current=False)


class Migration(migrations.Migration):
    dependencies = [
        ("question_bank", "0017_itemversion_evidence_citations"),
    ]

    operations = [
        migrations.RunPython(
            quarantine_pre_v2_reviewed_items,
            reverse_code=migrations.RunPython.noop,
        ),
    ]
