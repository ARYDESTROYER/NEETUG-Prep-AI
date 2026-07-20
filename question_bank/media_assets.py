from __future__ import annotations

import hashlib
import re
import struct
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.parse import quote

from django.conf import settings


class MediaAssetValidationError(ValueError):
    pass


MAX_MEDIA_ASSETS_PER_ITEM = 4
MAX_MEDIA_BYTES = 12 * 1024 * 1024
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
SHA256_PATTERN = re.compile(r"^[0-9a-f]{64}$")
PATH_PART_PATTERN = re.compile(r"^[a-z0-9][a-z0-9._-]{0,95}$")
REQUIRED_MEDIA_FIELDS = {
    "asset_key",
    "kind",
    "alt_text",
    "caption",
    "width",
    "height",
    "mime_type",
    "sha256",
    "provenance",
    "generation_mode",
    "review_status",
}


def media_asset_root() -> Path:
    configured: Any = getattr(
        settings,
        "QUESTION_MEDIA_ROOT",
        Path(__file__).resolve().parent / "media" / "original",
    )
    if not isinstance(configured, str | Path):
        raise MediaAssetValidationError("QUESTION_MEDIA_ROOT must be a filesystem path")
    return Path(configured).resolve()


def _asset_key(value: Any, *, index: int) -> str:
    if not isinstance(value, str) or not value.strip():
        raise MediaAssetValidationError(f"media_assets[{index}].asset_key is required")
    key = value.strip()
    path = PurePosixPath(key)
    if (
        len(key) > 192
        or path.is_absolute()
        or len(path.parts) < 2
        or any(
            part in {"", ".", ".."} or not PATH_PART_PATTERN.fullmatch(part) for part in path.parts
        )
        or path.suffix.casefold() != ".png"
    ):
        raise MediaAssetValidationError(
            f"media_assets[{index}].asset_key must be a safe relative PNG path"
        )
    return path.as_posix()


def normalize_media_assets(payload: Any) -> list[dict[str, Any]]:
    if payload is None:
        return []
    if not isinstance(payload, list):
        raise MediaAssetValidationError("'media_assets' must be an array")
    if len(payload) > MAX_MEDIA_ASSETS_PER_ITEM:
        raise MediaAssetValidationError(
            f"'media_assets' may contain at most {MAX_MEDIA_ASSETS_PER_ITEM} assets"
        )

    normalized: list[dict[str, Any]] = []
    seen_keys: set[str] = set()
    for index, raw in enumerate(payload, start=1):
        if not isinstance(raw, dict):
            raise MediaAssetValidationError(f"media_assets[{index}] must be an object")
        missing = sorted(REQUIRED_MEDIA_FIELDS - set(raw))
        extra = sorted(set(raw) - REQUIRED_MEDIA_FIELDS)
        if missing:
            raise MediaAssetValidationError(
                f"media_assets[{index}] is missing: {', '.join(missing)}"
            )
        if extra:
            raise MediaAssetValidationError(
                f"media_assets[{index}] has unsupported fields: {', '.join(extra)}"
            )

        asset_key = _asset_key(raw["asset_key"], index=index)
        if asset_key in seen_keys:
            raise MediaAssetValidationError(f"media_assets[{index}].asset_key is duplicated")
        seen_keys.add(asset_key)

        strings: dict[str, str] = {}
        for field in (
            "kind",
            "alt_text",
            "caption",
            "mime_type",
            "sha256",
            "provenance",
            "generation_mode",
            "review_status",
        ):
            value = raw[field]
            if not isinstance(value, str) or not value.strip():
                raise MediaAssetValidationError(
                    f"media_assets[{index}].{field} must be a nonempty string"
                )
            strings[field] = value.strip()

        if strings["kind"] != "IMAGE":
            raise MediaAssetValidationError(f"media_assets[{index}].kind must be IMAGE")
        if strings["mime_type"] != "image/png":
            raise MediaAssetValidationError(f"media_assets[{index}].mime_type must be image/png")
        if strings["provenance"] != "ORIGINAL_SYNTHETIC":
            raise MediaAssetValidationError(
                f"media_assets[{index}].provenance must be ORIGINAL_SYNTHETIC"
            )
        if strings["generation_mode"] != "BUILT_IN_IMAGEGEN":
            raise MediaAssetValidationError(
                f"media_assets[{index}].generation_mode must be BUILT_IN_IMAGEGEN"
            )
        if strings["review_status"] != "PENDING":
            raise MediaAssetValidationError(
                f"media_assets[{index}].review_status must remain PENDING until item review"
            )
        if len(strings["alt_text"]) > 500 or len(strings["caption"]) > 500:
            raise MediaAssetValidationError(
                f"media_assets[{index}] alt text and caption are limited to 500 characters"
            )
        if not SHA256_PATTERN.fullmatch(strings["sha256"].casefold()):
            raise MediaAssetValidationError(
                f"media_assets[{index}].sha256 must be a lowercase SHA-256 digest"
            )

        dimensions: dict[str, int] = {}
        for field in ("width", "height"):
            value = raw[field]
            if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 4096:
                raise MediaAssetValidationError(
                    f"media_assets[{index}].{field} must be an integer from 1 to 4096"
                )
            dimensions[field] = value

        normalized.append(
            {
                "asset_key": asset_key,
                "kind": strings["kind"],
                "alt_text": strings["alt_text"],
                "caption": strings["caption"],
                "width": dimensions["width"],
                "height": dimensions["height"],
                "mime_type": strings["mime_type"],
                "sha256": strings["sha256"].casefold(),
                "provenance": strings["provenance"],
                "generation_mode": strings["generation_mode"],
                "review_status": strings["review_status"],
            }
        )
    return normalized


def resolve_media_asset_path(asset_key: str) -> Path:
    normalized_key = _asset_key(asset_key, index=1)
    root = media_asset_root()
    resolved = (root / PurePosixPath(normalized_key)).resolve()
    try:
        resolved.relative_to(root)
    except ValueError as exc:
        raise MediaAssetValidationError("Media asset resolves outside the configured root") from exc
    return resolved


def verified_media_bytes(asset: dict[str, Any]) -> bytes:
    normalized = normalize_media_assets([asset])[0]
    path = resolve_media_asset_path(normalized["asset_key"])
    try:
        size = path.stat().st_size
    except OSError as exc:
        raise MediaAssetValidationError("Media asset is unavailable") from exc
    if not 1 <= size <= MAX_MEDIA_BYTES:
        raise MediaAssetValidationError("Media asset size is outside the allowed range")
    try:
        content = path.read_bytes()
    except OSError as exc:
        raise MediaAssetValidationError("Media asset is unavailable") from exc
    if hashlib.sha256(content).hexdigest() != normalized["sha256"]:
        raise MediaAssetValidationError("Media asset checksum does not match its frozen metadata")
    if len(content) < 24 or content[:8] != PNG_SIGNATURE or content[12:16] != b"IHDR":
        raise MediaAssetValidationError("Media asset is not a valid PNG image")
    width, height = struct.unpack(">II", content[16:24])
    if (width, height) != (normalized["width"], normalized["height"]):
        raise MediaAssetValidationError("Media asset dimensions do not match their frozen metadata")
    return content


def learner_media_assets(
    media_assets: Any,
    *,
    attempt_id: Any,
    question_token: str,
) -> list[dict[str, Any]]:
    normalized = normalize_media_assets(media_assets)
    return [
        {
            "kind": asset["kind"],
            "alt_text": asset["alt_text"],
            "caption": asset["caption"],
            "width": asset["width"],
            "height": asset["height"],
            "mime_type": asset["mime_type"],
            "provenance_label": "Original synthetic educational image",
            "review_status": asset["review_status"],
            "delivery_path": (
                f"assessments/{attempt_id}/items/{quote(question_token, safe='')}/media/"
                f"{quote(asset['asset_key'], safe='/')}/"
            ),
        }
        for asset in normalized
    ]
