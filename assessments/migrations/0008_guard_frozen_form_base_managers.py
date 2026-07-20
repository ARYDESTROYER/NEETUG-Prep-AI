from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("assessments", "0007_questionmessage_ai_consent_snapshot"),
    ]

    operations = [
        migrations.AlterModelOptions(
            name="formitem",
            options={
                "base_manager_name": "objects",
                "default_manager_name": "objects",
                "ordering": ("global_position",),
            },
        ),
        migrations.AlterModelOptions(
            name="formsection",
            options={
                "base_manager_name": "objects",
                "default_manager_name": "objects",
                "ordering": ("position",),
            },
        ),
        migrations.AlterModelOptions(
            name="testform",
            options={
                "base_manager_name": "objects",
                "default_manager_name": "objects",
                "ordering": ("-created_at",),
            },
        ),
    ]
