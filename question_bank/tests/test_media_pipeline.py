from __future__ import annotations

import copy
import hashlib
import struct
import zlib
from pathlib import Path
from typing import Any

import pytest

from question_bank.data.sample_catalog import sample_records
from question_bank.models import ContentSource, Item, ItemVersion
from question_bank.services.importer import import_records

pytestmark = pytest.mark.django_db


def _png_chunk(kind: bytes, payload: bytes) -> bytes:
    checksum = zlib.crc32(kind + payload) & 0xFFFFFFFF
    return struct.pack(">I", len(payload)) + kind + payload + struct.pack(">I", checksum)


def _png_bytes(*, rgba: bytes = b"\x14\x78\xc8\xff") -> bytes:
    if len(rgba) != 4:
        raise ValueError("A single RGBA pixel requires exactly four bytes")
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


def _sample_with_media(
    *,
    external_id: str,
    stem: str,
    media: dict[str, object],
) -> dict[str, Any]:
    record = copy.deepcopy(next(sample_records()))
    record["external_id"] = external_id
    record["title"] = external_id
    record["stem"] = stem
    record["media_assets"] = [media]
    return record


def test_importer_persists_verified_governed_media_metadata(
    seeded_curriculum: None,
    settings: Any,
    tmp_path: Path,
) -> None:
    settings.QUESTION_MEDIA_ROOT = tmp_path
    content = _png_bytes()
    asset_key = "integration/original-question.png"
    _write_asset(tmp_path, asset_key=asset_key, content=content)
    media = _media_metadata(asset_key=asset_key, content=content)
    record = _sample_with_media(
        external_id="MEDIA-PIPELINE-VALID-001",
        stem=(
            "A learner is shown an original synthetic clinical image. Which option best "
            "describes the governed media fixture?"
        ),
        media=media,
    )

    result = import_records([record])

    assert result.created == 1
    assert result.failed == 0
    version = ItemVersion.objects.get(item__external_id="MEDIA-PIPELINE-VALID-001")
    assert version.media_assets == [media]
    assert version.status == ItemVersion.Status.DRAFT
    assert version.is_current is False


def test_importer_rejects_unsafe_paths_and_tampered_media_without_partial_writes(
    seeded_curriculum: None,
    settings: Any,
    tmp_path: Path,
) -> None:
    settings.QUESTION_MEDIA_ROOT = tmp_path
    content = _png_bytes()
    asset_key = "integration/tampered-question.png"
    _write_asset(tmp_path, asset_key=asset_key, content=content)

    unsafe_media = _media_metadata(asset_key=asset_key, content=content)
    unsafe_media["asset_key"] = "../outside-question.png"
    unsafe = _sample_with_media(
        external_id="MEDIA-PIPELINE-UNSAFE-001",
        stem=(
            "An unsafe media path is supplied with an otherwise valid original question. "
            "Which governance check must reject it?"
        ),
        media=unsafe_media,
    )

    tampered_media = _media_metadata(
        asset_key=asset_key, content=_png_bytes(rgba=b"\x00\x00\x00\xff")
    )
    tampered = _sample_with_media(
        external_id="MEDIA-PIPELINE-TAMPERED-001",
        stem=(
            "A stored image no longer matches its frozen digest. Which integrity control must "
            "prevent the question from being imported?"
        ),
        media=tampered_media,
    )

    result = import_records([unsafe, tampered])

    assert result.failed == 2
    assert result.created == 0
    assert "safe relative PNG path" in str(result.errors[0]["error"])
    assert "MEDIA_ASSET_INTEGRITY_FAILED" in str(result.errors[1]["error"])
    assert "checksum does not match" in str(result.errors[1]["error"])
    assert not Item.objects.filter(
        external_id__in=("MEDIA-PIPELINE-UNSAFE-001", "MEDIA-PIPELINE-TAMPERED-001")
    ).exists()
    assert ItemVersion.objects.count() == 0
    assert ContentSource.objects.count() == 0
