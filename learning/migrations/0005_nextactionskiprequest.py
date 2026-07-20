import uuid

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("learning", "0004_planactivityevent_idempotency"),
    ]

    operations = [
        migrations.CreateModel(
            name="NextActionSkipRequest",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4,
                        editable=False,
                        primary_key=True,
                        serialize=False,
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("idempotency_key", models.CharField(max_length=64)),
                (
                    "request_fingerprint",
                    models.CharField(editable=False, max_length=64),
                ),
                ("response_snapshot", models.JSONField(blank=True, default=dict)),
                (
                    "activity",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="skip_requests",
                        to="learning.planactivity",
                    ),
                ),
                (
                    "learner",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="next_action_skip_requests",
                        to="accounts.learner",
                    ),
                ),
            ],
            options={
                "ordering": ["created_at"],
                "constraints": [
                    models.UniqueConstraint(
                        fields=("learner", "idempotency_key"),
                        name="uniq_learner_next_skip_key",
                    )
                ],
            },
        ),
    ]
