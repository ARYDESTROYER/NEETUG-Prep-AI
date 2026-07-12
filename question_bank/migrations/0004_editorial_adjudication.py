import django.db.models.deletion
from django.db import migrations, models
from django.db.models import Q


def backfill_editorial_snapshots(apps, schema_editor):
    EditorialQueueEntry = apps.get_model("question_bank", "EditorialQueueEntry")
    for entry in EditorialQueueEntry.objects.select_related("report__form_item").iterator():
        entry.item_version_id = entry.report.form_item.item_version_id
        entry.report_category = entry.report.category
        entry.save(update_fields=("item_version", "report_category"))


class Migration(migrations.Migration):
    dependencies = [
        ("question_bank", "0003_editorialqueueentry"),
    ]

    operations = [
        migrations.AlterField(
            model_name="editorialqueueentry",
            name="report",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="editorial_queue_entries",
                to="assessments.itemreport",
            ),
        ),
        migrations.AlterField(
            model_name="editorialqueueentry",
            name="source_event",
            field=models.OneToOneField(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="editorial_queue_entry",
                to="assessments.outboxevent",
            ),
        ),
        migrations.AddField(
            model_name="editorialqueueentry",
            name="item_version",
            field=models.ForeignKey(
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="editorial_queue_entries",
                to="question_bank.itemversion",
            ),
        ),
        migrations.AddField(
            model_name="editorialqueueentry",
            name="report_category",
            field=models.CharField(default="", max_length=20),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name="editorialqueueentry",
            name="adjudication_decision",
            field=models.CharField(
                choices=[
                    ("PENDING", "Pending"),
                    ("UPHOLD", "Uphold report"),
                    ("REJECT", "Reject report"),
                ],
                default="PENDING",
                max_length=16,
            ),
        ),
        migrations.AddField(
            model_name="editorialqueueentry",
            name="adjudication_key",
            field=models.CharField(blank=True, max_length=128),
        ),
        migrations.AddField(
            model_name="editorialqueueentry",
            name="adjudicated_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="editorialqueueentry",
            name="adjudicated_by",
            field=models.CharField(blank=True, max_length=255),
        ),
        migrations.AddField(
            model_name="editorialqueueentry",
            name="invalidated_evidence_count",
            field=models.PositiveIntegerField(default=0),
        ),
        migrations.RunPython(backfill_editorial_snapshots, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="editorialqueueentry",
            name="item_version",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="editorial_queue_entries",
                to="question_bank.itemversion",
            ),
        ),
        migrations.AddConstraint(
            model_name="editorialqueueentry",
            constraint=models.UniqueConstraint(
                fields=("adjudication_key",),
                condition=~Q(adjudication_key=""),
                name="qb_editorial_adjudication_key_unique",
            ),
        ),
        migrations.AddConstraint(
            model_name="editorialqueueentry",
            constraint=models.CheckConstraint(
                condition=(
                    Q(
                        adjudication_decision="PENDING",
                        adjudicated_at__isnull=True,
                        adjudicated_by="",
                    )
                    | Q(
                        adjudication_decision__in=("UPHOLD", "REJECT"),
                        adjudicated_at__isnull=False,
                    )
                ),
                name="qb_editorial_adjudication_coherent",
            ),
        ),
    ]
