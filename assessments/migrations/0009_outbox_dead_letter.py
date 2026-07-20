from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("assessments", "0008_guard_frozen_form_base_managers"),
    ]

    operations = [
        migrations.AddField(
            model_name="outboxevent",
            name="dead_lettered_at",
            field=models.DateTimeField(blank=True, db_index=True, null=True),
        ),
    ]
