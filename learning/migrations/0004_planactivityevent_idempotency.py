import learning.models
from django.db import migrations, models


def backfill_event_idempotency_keys(apps, schema_editor):
    event_model = apps.get_model("learning", "PlanActivityEvent")
    for event in event_model.objects.only("id").iterator(chunk_size=500):
        event_model.objects.filter(pk=event.pk).update(
            idempotency_key=f"legacy:{event.pk.hex}"
        )


class Migration(migrations.Migration):
    dependencies = [
        ("learning", "0003_learningevidence_invalidated_at_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="planactivityevent",
            name="idempotency_key",
            field=models.CharField(editable=False, max_length=64, null=True),
        ),
        migrations.RunPython(backfill_event_idempotency_keys, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="planactivityevent",
            name="idempotency_key",
            field=models.CharField(
                default=learning.models.generate_plan_activity_event_idempotency_key,
                editable=False,
                max_length=64,
            ),
        ),
        migrations.AddConstraint(
            model_name="planactivityevent",
            constraint=models.UniqueConstraint(
                fields=("activity", "idempotency_key"),
                name="uniq_activity_event_idempotency",
            ),
        ),
    ]
