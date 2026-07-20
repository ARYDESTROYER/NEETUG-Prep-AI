from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("question_bank", "0018_quarantine_pre_v2_reviewed_items"),
    ]

    operations = [
        migrations.AddField(
            model_name="itemversion",
            name="media_assets",
            field=models.JSONField(
                blank=True,
                default=list,
                help_text=(
                    "Immutable original-media metadata. Files remain backend-owned and are "
                    "delivered only through an attempt-bound opaque question token."
                ),
            ),
        ),
    ]
