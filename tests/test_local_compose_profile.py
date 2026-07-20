from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_loopback_personal_use_profile_has_a_bounded_intensive_study_allocation():
    compose = (ROOT / "compose.yaml").read_text()
    boundaries = {
        "migrate": "api",
        "api": "web",
        "worker": "beat",
        "beat": "volumes",
    }
    backend_blocks = {
        service: compose.split(f"\n  {service}:\n", 1)[1].split(f"\n  {next_service}:\n", 1)[0]
        for service, next_service in boundaries.items()
    }
    for block in backend_blocks.values():
        assert 'ASSESSMENT_DAILY_LIMIT: "40"' in block
        assert 'ASSESSMENT_GUEST_DAILY_LIMIT: "40"' in block

    settings_source = (ROOT / "config" / "settings.py").read_text()
    assert 'env_int("ASSESSMENT_DAILY_LIMIT", 12, minimum=1)' in settings_source
    assert 'env_int("ASSESSMENT_GUEST_DAILY_LIMIT", 6, minimum=1)' in settings_source
