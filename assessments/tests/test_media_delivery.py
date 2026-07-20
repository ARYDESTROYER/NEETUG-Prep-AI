from __future__ import annotations

import hashlib
import json
import struct
import zlib
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from accounts.models import Learner
from assessments.models import TestForm as AssessmentForm
from assessments.services import (
    assemble_test_form,
    complete_attempt,
    create_attempt,
    start_attempt,
)
from assessments.tests.helpers import create_environment

pytestmark = pytest.mark.django_db

SAFE_MEDIA_FIELDS = {
    "kind",
    "alt_text",
    "caption",
    "width",
    "height",
    "mime_type",
    "provenance_label",
    "review_status",
    "delivery_path",
}
INTERNAL_MEDIA_FIELDS = {
    "asset_key",
    "sha256",
    "provenance",
    "generation_mode",
}


def _png_chunk(kind: bytes, payload: bytes) -> bytes:
    checksum = zlib.crc32(kind + payload) & 0xFFFFFFFF
    return struct.pack(">I", len(payload)) + kind + payload + struct.pack(">I", checksum)


def _png_bytes(*, rgba: bytes = b"\x14\x78\xc8\xff") -> bytes:
    header = struct.pack(">IIBBBBB", 1, 1, 8, 6, 0, 0, 0)
    return b"".join(
        (
            b"\x89PNG\r\n\x1a\n",
            _png_chunk(b"IHDR", header),
            _png_chunk(b"IDAT", zlib.compress(b"\x00" + rgba)),
            _png_chunk(b"IEND", b""),
        )
    )


def _write_asset(root: Path, *, asset_key: str, content: bytes) -> Path:
    path = root / asset_key
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return path


def _media_metadata(*, asset_key: str, content: bytes) -> dict[str, object]:
    return {
        "asset_key": asset_key,
        "kind": "IMAGE",
        "alt_text": "A synthetic one-pixel clinical image fixture.",
        "caption": "Original synthetic image used only for integration testing.",
        "width": 1,
        "height": 1,
        "mime_type": "image/png",
        "sha256": hashlib.sha256(content).hexdigest(),
        "provenance": "ORIGINAL_SYNTHETIC",
        "generation_mode": "BUILT_IN_IMAGEGEN",
        "review_status": "PENDING",
    }


def _client_for(learner: Learner) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=learner)
    return client


def _active_media_attempt(*, media: dict[str, object]):
    environment = create_environment(
        total_questions=1,
        subject_count=1,
        item_count=1,
        media_assets=[media],
    )
    learner = Learner.objects.create()
    form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.MIXED,
        learner=learner,
        question_count=1,
    )
    attempt = create_attempt(learner=learner, test_form=form)
    started_at = timezone.now()
    start_attempt(attempt_id=attempt.pk, learner=learner, now=started_at)
    return learner, attempt, started_at


def test_current_and_review_payloads_expose_only_safe_media_fields(
    settings: Any,
    tmp_path: Path,
) -> None:
    settings.QUESTION_MEDIA_ROOT = tmp_path
    content = _png_bytes()
    asset_key = "integration/learner-question.png"
    _write_asset(tmp_path, asset_key=asset_key, content=content)
    media_metadata = _media_metadata(asset_key=asset_key, content=content)
    learner, attempt, started_at = _active_media_attempt(media=media_metadata)
    client = _client_for(learner)

    current = client.get(reverse("assessments:current-item", args=[attempt.pk]))

    assert current.status_code == status.HTTP_200_OK
    assert len(current.data["media"]) == 1
    active_media = current.data["media"][0]
    assert set(active_media) == SAFE_MEDIA_FIELDS
    assert INTERNAL_MEDIA_FIELDS.isdisjoint(active_media)
    assert active_media == {
        "kind": "IMAGE",
        "alt_text": media_metadata["alt_text"],
        "caption": media_metadata["caption"],
        "width": 1,
        "height": 1,
        "mime_type": "image/png",
        "provenance_label": "Original synthetic educational image",
        "review_status": "PENDING",
        "delivery_path": (
            f"assessments/{attempt.pk}/items/{current.data['question_token']}/media/{asset_key}/"
        ),
    }
    serialized_current_media = json.dumps(current.json()["media"])
    assert all(f'"{field}"' not in serialized_current_media for field in INTERNAL_MEDIA_FIELDS)
    assert str(media_metadata["sha256"]) not in serialized_current_media

    complete_attempt(
        attempt_id=attempt.pk,
        learner=learner,
        now=started_at + timedelta(seconds=5),
    )
    review = client.get(reverse("assessments:assessment-review", args=[attempt.pk]))

    assert review.status_code == status.HTTP_200_OK
    assert review.data["items"][0]["media"] == [active_media]
    serialized_review_media = json.dumps(review.json()["items"][0]["media"])
    assert all(f'"{field}"' not in serialized_review_media for field in INTERNAL_MEDIA_FIELDS)
    assert str(media_metadata["sha256"]) not in serialized_review_media


def test_media_endpoint_is_learner_scoped_token_bound_and_checksum_verified(
    settings: Any,
    tmp_path: Path,
) -> None:
    settings.QUESTION_MEDIA_ROOT = tmp_path
    content = _png_bytes()
    asset_key = "integration/learner-question.png"
    asset_path = _write_asset(tmp_path, asset_key=asset_key, content=content)
    media_metadata = _media_metadata(asset_key=asset_key, content=content)
    learner, attempt, _started_at = _active_media_attempt(media=media_metadata)
    owner = _client_for(learner)
    current = owner.get(reverse("assessments:current-item", args=[attempt.pk]))
    question_token = current.data["question_token"]
    media_url = reverse(
        "assessments:item-media",
        args=[attempt.pk, question_token, asset_key],
    )

    delivered = owner.get(media_url)

    assert delivered.status_code == status.HTTP_200_OK
    assert delivered.content == content
    assert delivered.headers["Content-Type"] == "image/png"
    assert delivered.headers["Content-Length"] == str(len(content))
    assert delivered.headers["Content-Disposition"] == 'inline; filename="question-image.png"'
    assert delivered.headers["Cache-Control"] == "private, max-age=31536000, immutable"
    assert delivered.headers["ETag"] == f'"{media_metadata["sha256"]}"'
    assert delivered.headers["Cross-Origin-Resource-Policy"] == "same-origin"
    assert delivered.headers["X-Content-Type-Options"] == "nosniff"

    not_modified = owner.get(
        media_url,
        HTTP_IF_NONE_MATCH=delivered.headers["ETag"],
    )
    assert not_modified.status_code == status.HTTP_304_NOT_MODIFIED
    assert not not_modified.content
    assert not_modified.headers["ETag"] == delivered.headers["ETag"]

    other_learner = Learner.objects.create()
    assert _client_for(other_learner).get(media_url).status_code == status.HTTP_404_NOT_FOUND
    wrong_token_url = reverse(
        "assessments:item-media",
        args=[attempt.pk, "x" * 43, asset_key],
    )
    assert owner.get(wrong_token_url).status_code == status.HTTP_404_NOT_FOUND

    asset_path.write_bytes(_png_bytes(rgba=b"\x00\x00\x00\xff"))
    assert owner.get(media_url).status_code == status.HTTP_404_NOT_FOUND
