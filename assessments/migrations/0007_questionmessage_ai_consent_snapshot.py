from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("assessments", "0006_remove_attempt_assess_attempt_timestamps_coherent_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="questionmessage",
            name="ai_consent_granted_at_snapshot",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="questionmessage",
            name="ai_consent_version_snapshot",
            field=models.CharField(blank=True, max_length=32),
        ),
    ]
