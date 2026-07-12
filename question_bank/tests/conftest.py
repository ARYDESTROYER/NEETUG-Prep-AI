import pytest
from django.core.management import call_command


@pytest.fixture
def seeded_curriculum(db):
    call_command("seed_neetpg_curriculum", verbosity=0)
