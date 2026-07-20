from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("learning", "0005_nextactionskiprequest"),
    ]

    operations = [
        migrations.AddField(
            model_name="forecastsnapshot",
            name="calibration",
            field=models.JSONField(
                blank=True,
                default=dict,
                help_text=(
                    "Eligibility, sample-size, recent-weighted estimate, and uncertainty "
                    "metadata from completed 180-question full mocks."
                ),
            ),
        ),
        migrations.AlterField(
            model_name="forecastsnapshot",
            name="model_version",
            field=models.CharField(default="forecast-full-mock-v2", max_length=64),
        ),
    ]
