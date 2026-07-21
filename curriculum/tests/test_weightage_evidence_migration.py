from __future__ import annotations

import pytest
from django.core.management import call_command
from django.db import connection
from django.db.migrations.executor import MigrationExecutor

from curriculum.models import (
    WeightageEvidenceArtifact,
    WeightageEvidenceGroupMembership,
    WeightageEvidenceObservation,
    WeightageEvidenceSource,
)


@pytest.fixture(autouse=True)
def restore_current_migration_state():
    yield
    executor = MigrationExecutor(connection)
    executor.migrate(executor.loader.graph.leaf_nodes())


@pytest.mark.postgresql
@pytest.mark.django_db(transaction=True)
def test_0006_preserves_0005_ledger_and_appends_receipts_idempotently() -> None:
    call_command("seed_neetpg_curriculum", verbosity=0)
    source_fingerprints = dict(
        WeightageEvidenceSource.objects.values_list("source_key", "evidence_fingerprint")
    )
    observation_fingerprints = set(
        WeightageEvidenceObservation.objects.values_list("evidence_fingerprint", flat=True)
    )

    executor = MigrationExecutor(connection)
    executor.migrate(
        [("curriculum", "0005_weightageevidencesource_weightageevidenceobservation_and_more")]
    )
    old_apps = executor.loader.project_state(
        [("curriculum", "0005_weightageevidencesource_weightageevidenceobservation_and_more")]
    ).apps
    assert old_apps.get_model("curriculum", "WeightageEvidenceSource").objects.count() == 8
    assert old_apps.get_model("curriculum", "WeightageEvidenceObservation").objects.count() == 109

    executor = MigrationExecutor(connection)
    executor.migrate([("curriculum", "0006_weightageevidenceartifact_and_more")])
    call_command("seed_neetpg_weightage_evidence", verbosity=0)

    assert source_fingerprints == dict(
        WeightageEvidenceSource.objects.values_list("source_key", "evidence_fingerprint")
    )
    assert observation_fingerprints == set(
        WeightageEvidenceObservation.objects.values_list("evidence_fingerprint", flat=True)
    )
    assert WeightageEvidenceArtifact.objects.count() == 8
    assert WeightageEvidenceGroupMembership.objects.count() == 41

    call_command("seed_neetpg_weightage_evidence", verbosity=0)
    assert WeightageEvidenceArtifact.objects.count() == 8
    assert WeightageEvidenceGroupMembership.objects.count() == 41
