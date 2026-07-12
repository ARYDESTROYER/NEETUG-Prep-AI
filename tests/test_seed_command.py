import pytest
from django.core.management import call_command

from curriculum.models import ExamCycle, Subject
from question_bank.models import Item, ItemVersion

pytestmark = pytest.mark.django_db


def test_top_level_seed_command_is_idempotent_and_keeps_all_bundled_content_non_operational():
    call_command("seed_neetpg", items_per_subject=1, verbosity=0)
    first_count = Item.objects.count()

    call_command("seed_neetpg", items_per_subject=1, verbosity=0)

    assert ExamCycle.objects.filter(code="neet-pg-2026", is_published=True).count() == 1
    assert Subject.objects.filter(exam_family__code="neet-pg", is_current=True).count() == 19
    assert first_count == 38
    assert Item.objects.count() == first_count
    assert ItemVersion.objects.operational().count() == 0
