from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Any
from urllib.parse import quote, unquote, urljoin, urlparse

import httpx
from django.db import transaction
from django.db.models.query import QuerySet
from django.utils import timezone

from curriculum.models import Concept, Domain, Subject, Topic, WeightageEntry
from question_bank.models import (
    ContentSource,
    ExternalCandidateAdaptation,
    ExternalCandidateAdaptationDecision,
    ExternalCandidateProvenance,
    ExternalDatasetRightsDecision,
    ExternalDatasetSnapshot,
    ExternalQuestionCandidate,
    ReviewStatus,
    external_candidate_content_hash,
    normalize_stem,
    stem_fingerprint,
)

ADAPTER_VERSION = "external-candidates-v1"
MAX_RECORD_BYTES = 2_000_000
MAX_METADATA_BYTES = 64_000
MAX_REMOTE_FILE_BYTES = 100_000_000
HF_ALLOWED_HOSTS = frozenset({"huggingface.co", "us.aws.cdn.hf.co"})
SHA40_RE = re.compile(r"^[0-9a-f]{40}$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
COLLEGEDUNIA_BLOCKED_DATASET_ID = "collegedunia/neet-pg-question-paper-collection"
COLLEGEDUNIA_QUESTION_PAPER_LANDING_URL = "https://collegedunia.com/exams/neet-pg/question-paper"
COLLEGEDUNIA_USAGE_POLICY_URL = "https://collegedunia.com/website-usage-policy"
COLLEGEDUNIA_QUESTION_PAPER_AUDIT_DATE = "2026-07-13"
COLLEGEDUNIA_REVIEWED_PDF_URLS = (
    "https://image-static.collegedunia.com/public/image/"
    "NEET_PG_2025_Question_Paper_886678516337d30b4b692e892fd5518e.pdf",
    "https://image-static.collegedunia.com/public/image/"
    "NEET_PG_2025_Question_Paper_with_Solutions_09c31bd65a76f1c0be512c73a96b2270.pdf",
    "https://image-static.collegedunia.com/public/image/"
    "neet-pg-2024-question-paper-shift-1questions-1782119242.pdf",
    "https://assets.collegedunia.com/public/image/"
    "neet_pg_2023_1a48116a27c17169dfb5d22c9c7bc28e.pdf",
    "https://assets.collegedunia.com/public/image/"
    "NEET_PG_2022_PYQs_Copy_1__f2f2a6afb699668744e5d0833140f608.pdf",
    "https://image-static.collegedunia.com/public/image/"
    "neet-pg-2021-question-paper-with-solutions-pdfquestions-1782204962.pdf",
    "https://image-static.collegedunia.com/public/image/"
    "neet-pg-2020-question-paper-with-answer-key-pdfs-january-5questions-1782211415.pdf",
    "https://image-static.collegedunia.com/public/image/"
    "neet-pg-2019-question-paperquestions-1782215440.pdf",
    "https://image-static.collegedunia.com/public/image/"
    "1782220287_neet-pg-anatomy-embryology-pharyngeal-arches-and-neural-crest-"
    "derivatives_questions.pdf",
    "https://image-static.collegedunia.com/public/image/1782276679_neet-pg-2017_questions.pdf",
    "https://images.collegedunia.com/public/college_data/images/entrance/sample_paper/"
    "1642238047NEET%20PG%202016.pdf",
    "https://assets.collegedunia.com/public/college_data/images/entrance/sample_paper/"
    "1642238046NEET%20PG%202016%20Answer%20Key-converted.pdf",
    "https://image-static.collegedunia.com/public/image/1782282868_neet-pg-2014_questions.pdf",
    "https://image-static.collegedunia.com/public/image/1782285163_neet-pg-2013_questions.pdf",
    "https://image-static.collegedunia.com/public/image/1782287601_neet-pg-2012_questions.pdf",
    "https://image-static.collegedunia.com/public/image/1782306651_neet-pg-2011_questions.pdf",
    "https://image-static.collegedunia.com/public/image/1782322618_neet-pg-2010_questions.pdf",
)
PREPP_NEETPG_2025_BLOCKED_DATASET_ID = "prepp/neet-pg-2025-memory-based-paper-pair"
PREPP_NEETPG_2025_AUDIT_DATE = "2026-07-18"
PREPP_NEETPG_2025_DECLARED_QUESTION_COUNT = 200
PREPP_NEETPG_2025_ARTIFACTS = (
    {
        "role": "question_paper",
        "filename": "neet-pg-2025-question-paper-pdf-aug-03-2025-1781083284.pdf",
        "sha256": "a0cd38d096c60db9edec89bcdee76c1b5f03577a48b667892faa111efe201cff",
        "byte_count": 2_531_625,
        "page_count": 80,
    },
    {
        "role": "answer_key",
        "filename": "neet-pg-2025-answer-key-pdf-aug-03-2025-1781083495.pdf",
        "sha256": "f94be3005356a3796578cd6992d2d011251f4d49d91b00a84577b71afc867614",
        "byte_count": 543_234,
        "page_count": 8,
    },
)


class ExternalCandidateImportError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class DatasetPartition:
    config: str
    split: str
    adapter: str
    language: str
    content_role: str
    expected_rows: int | None
    admission_report: Mapping[str, Any] = field(default_factory=dict)
    allowed_normalization_methods: tuple[str, ...] = ("identity-json-v1",)
    expected_source_file_sha256: str | None = None
    expected_normalized_file_sha256: str | None = None
    remote_path: str | None = None
    remote_format: str | None = None
    archive_member: str | None = None


@dataclass(frozen=True, slots=True)
class AllowedDataset:
    dataset_id: str
    revision: str
    dataset_card_license_name: str
    dataset_card_license_url: str
    dataset_card_license_assertion: str
    partitions: tuple[DatasetPartition, ...]


def _mediqal_partitions() -> tuple[DatasetPartition, ...]:
    rows = {
        ("mcqu", "train"): 10113,
        ("mcqu", "validation"): 2561,
        ("mcqu", "test"): 4343,
    }
    hashes = {
        ("mcqu", "train"): "7c8f5bae0255e297955da633101bd0d43784be9fe4972572465c1285783f13f2",
        ("mcqu", "validation"): "ef0af56870fe1b958a066a14c2099a00d5a2e82d90b96d67fa90e2c270f37015",
        ("mcqu", "test"): "4801aee3e62f9e1d6ebc33c549f8f91767bd2ccc3be222d6c20db73abe078ed7",
    }
    return tuple(
        DatasetPartition(
            config=config,
            split=split,
            adapter="mediqal",
            language="fr",
            content_role=ExternalDatasetSnapshot.ContentRole.ASSESSMENT_CANDIDATE,
            expected_rows=count,
            expected_source_file_sha256=hashes[(config, split)],
            expected_normalized_file_sha256=hashes[(config, split)],
            remote_path=f"{config}/{split}.json",
            remote_format="jsonl",
        )
        for (config, split), count in rows.items()
    )


ALLOWED_DATASETS: dict[str, AllowedDataset] = {
    "HPAI-BSC/CareQA": AllowedDataset(
        dataset_id="HPAI-BSC/CareQA",
        revision="1d976cc544ccb9dfc96e14439e6840e8a810cec5",
        dataset_card_license_name="Apache-2.0 (dataset-card assertion)",
        dataset_card_license_url="https://www.apache.org/licenses/LICENSE-2.0",
        dataset_card_license_assertion=(
            "The Hugging Face dataset card asserts Apache-2.0 for CareQA. The official-exam "
            "source chain and GPT-4 English translation remain pending independent rights, "
            "clinical, and editorial review; this assertion is not permission to serve rows."
        ),
        partitions=(
            DatasetPartition(
                config="CareQA_en",
                split="test",
                adapter="careqa",
                language="en",
                content_role=ExternalDatasetSnapshot.ContentRole.ASSESSMENT_CANDIDATE,
                expected_rows=5621,
                expected_source_file_sha256=(
                    "1d694124ee73130d0fcff7bafa9f61d0de26d0f2f9398a24559e53bb9aea3c40"
                ),
                expected_normalized_file_sha256=(
                    "1d694124ee73130d0fcff7bafa9f61d0de26d0f2f9398a24559e53bb9aea3c40"
                ),
                remote_path="CareQA_en.json",
                remote_format="json-array",
            ),
        ),
    ),
    "ANR-MALADES/MediQAl": AllowedDataset(
        dataset_id="ANR-MALADES/MediQAl",
        revision="5af34948a74c7b8807c476204a21149ffb00ea2c",
        dataset_card_license_name="CC BY 4.0 (dataset-card assertion)",
        dataset_card_license_url="https://creativecommons.org/licenses/by/4.0/",
        dataset_card_license_assertion=(
            "The MediQAl dataset card asserts CC BY 4.0. Every row remains quarantined and "
            "rights-pending until the underlying French examination provenance, attribution, "
            "translation/adaptation needs, and medical accuracy are independently reviewed."
        ),
        partitions=_mediqal_partitions(),
    ),
    "EleutherAI/headqa": AllowedDataset(
        dataset_id="EleutherAI/headqa",
        revision="3860ebd7b109f45dfa97a9c8cb31b564165ca0f1",
        dataset_card_license_name="other (dataset-card assertion)",
        dataset_card_license_url="",
        dataset_card_license_assertion=(
            "The canonical Hugging Face card declares the non-standard value 'other'. Spanish "
            "Ministry examination reuse terms and English translation rights must be independently "
            "verified for every row before any promotion; the upstream software MIT license is not "
            "treated as a license to the questions."
        ),
        partitions=tuple(
            DatasetPartition(
                config=language,
                split=split,
                adapter="headqa",
                language=language,
                content_role=ExternalDatasetSnapshot.ContentRole.ASSESSMENT_CANDIDATE,
                expected_rows={"train": 2589, "validation": 1336, "test": 2675}[split],
                admission_report={
                    "source_rows_observed": {
                        "train": 2657,
                        "validation": 1366,
                        "test": 2742,
                    }[split],
                    "admitted_rows": {
                        "train": 2589,
                        "validation": 1336,
                        "test": 2675,
                    }[split],
                    "excluded_rows": {"train": 68, "validation": 30, "test": 67}[split],
                    "exclusion_reason": (
                        "Image-dependent row excluded because canonical text lacks the referenced "
                        "image and image rights/complete visual context are not approved."
                    ),
                    "exclusion_manifest_sha256": {
                        "train": "ab709a062f960413a4a7e23e6d1bbe1a876c1ce7914b2a8bcad578a6a0249e3f",
                        "validation": "308a0f1c6b0c28270a2fc0c2aca798775a55b08317a79676842a9f52424d707f",
                        "test": "a039c9b10cf778bc5c084dde67d374c52028d15499ca33c542b228b0961c527b",
                    }[split],
                    "exclusion_manifest_locator": (
                        f"repo://question_bank/data/headqa_image_exclusions.jsonl#{split}"
                    ),
                    "full_manifest_sha256": (
                        "32c8515758b53f4a988c602aefcec07a9ef1365e541b142606382441415deed0"
                    ),
                    "upstream_repository_revision": ("da54ff230ed62664ca6eebd7ccfd2b7081f2c651"),
                    "upstream_archive_sha256": (
                        "21ca4e48930a3afe63d50d722b6b335ecb636e283489713ac3e8706db20ed92e"
                    ),
                    "expected_normalized_file_sha256": {
                        "train": "32a4747e888e2f0abdbcfd33c9593c3457600f2b7044f8cae6d8181b9585d7b1",
                        "validation": "7026390ac1dbf17b2a7642b952fda320c97e9348a22875aac5ea7ec8391169d7",
                        "test": "dc4bcf6563decf828d0b3948052a5883930270608b4c7d740d937bab8fdc5dfd",
                    }[split],
                },
                allowed_normalization_methods=("headqa-pyarrow-jsonl-v1+image-exclusion-v1",),
                expected_source_file_sha256={
                    "train": "ce61d980a13e0119c4e894c924e6ebcd5678be282e162031a26b7301c3bdae3d",
                    "validation": "27bed84d8819f02c3d4daae75448abbca42febb599613b4a8e8db770f873816c",
                    "test": "e7d06037483f553b3927e197b1d9d918e5b75cc7926ccfe438d9f786e19f8d6d",
                }[split],
                expected_normalized_file_sha256={
                    "train": "32a4747e888e2f0abdbcfd33c9593c3457600f2b7044f8cae6d8181b9585d7b1",
                    "validation": "7026390ac1dbf17b2a7642b952fda320c97e9348a22875aac5ea7ec8391169d7",
                    "test": "dc4bcf6563decf828d0b3948052a5883930270608b4c7d740d937bab8fdc5dfd",
                }[split],
                remote_path=f"{language}/{split}.parquet",
                remote_format="parquet-local-conversion",
            )
            for language in ("en",)
            for split in ("train", "validation", "test")
        ),
    ),
    "abachaa/MedQuAD": AllowedDataset(
        dataset_id="abachaa/MedQuAD",
        revision="577bd37b96c02d1833b2c9eed2de9f96964e96cb",
        dataset_card_license_name="CC BY 4.0 (repository assertion)",
        dataset_card_license_url="https://creativecommons.org/licenses/by/4.0/",
        dataset_card_license_assertion=(
            "The canonical MedQuAD repository declares CC BY 4.0. Only the 16,407 answer-present "
            "pairs may enter learning-source staging. Every original agency URL and identifier must "
            "be preserved and source-level rights/currentness must still be reviewed."
        ),
        partitions=(
            DatasetPartition(
                config="canonical-xml",
                split="answer-present",
                adapter="medquad",
                language="en",
                content_role=ExternalDatasetSnapshot.ContentRole.LEARNING_SOURCE,
                expected_rows=16407,
                allowed_normalization_methods=("medquad-canonical-xml-v1",),
            ),
        ),
    ),
}


@dataclass(slots=True)
class ExternalImportResult:
    dry_run: bool = False
    processed: int = 0
    candidates_created: int = 0
    provenances_created: int = 0
    deduplicated: int = 0
    skipped: int = 0
    failed: int = 0
    unmapped: int = 0
    partially_mapped: int = 0
    fully_auto_mapped: int = 0
    source_identity_conflicts: int = 0
    batches: int = 0
    errors: list[dict[str, Any]] = field(default_factory=list)

    def add_error(self, *, index: int, row_id: str, error: str) -> None:
        self.failed += 1
        if len(self.errors) < 100:
            self.errors.append({"index": index, "source_row_id": row_id, "error": error})

    def merge(self, other: ExternalImportResult) -> None:
        for field_name in (
            "processed",
            "candidates_created",
            "provenances_created",
            "deduplicated",
            "skipped",
            "failed",
            "unmapped",
            "partially_mapped",
            "fully_auto_mapped",
            "source_identity_conflicts",
            "batches",
        ):
            setattr(self, field_name, getattr(self, field_name) + getattr(other, field_name))
        self.errors.extend(other.errors[: max(0, 100 - len(self.errors))])

    def as_dict(self) -> dict[str, Any]:
        return {
            "dry_run": self.dry_run,
            "processed": self.processed,
            "candidates_created": self.candidates_created,
            "provenances_created": self.provenances_created,
            "deduplicated": self.deduplicated,
            "skipped": self.skipped,
            "failed": self.failed,
            "unmapped": self.unmapped,
            "partially_mapped": self.partially_mapped,
            "fully_auto_mapped": self.fully_auto_mapped,
            "source_identity_conflicts": self.source_identity_conflicts,
            "batches": self.batches,
            "errors_truncated": self.failed > len(self.errors),
            "errors": self.errors,
        }


@dataclass(frozen=True, slots=True)
class NormalizedCandidate:
    source_row_id: str
    source_row_index: int | None
    source_record_hash: str
    stem: str
    options: list[dict[str, str]]
    correct_labels: list[str]
    explanation: str
    question_kind: str
    language: str
    content_role: str
    content_hash: str
    source_url: str
    source_subject: str
    source_domain: str
    source_topic: str
    source_concept: str
    source_year: str
    source_metadata: dict[str, Any]
    answer_caveat: str


@dataclass(frozen=True, slots=True)
class ResolvedMapping:
    subject: Subject | None
    domain: Domain | None
    topic: Topic | None
    concept: Concept | None
    weightage_entry: WeightageEntry | None
    status: str
    confidence: Decimal
    method: str
    taxonomy_map_version: str


def _key(value: str) -> str:
    value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode().casefold()
    return re.sub(r"[^a-z0-9]+", "-", value).strip("-")


SOURCE_TAXONOMY_ALIASES: dict[str, tuple[str, str | None, Decimal]] = {
    "anatomy": ("anatomy", "general-anatomy", Decimal("0.85")),
    "embryology": ("anatomy", "embryology", Decimal("0.80")),
    "histology": ("anatomy", "histology", Decimal("0.80")),
    "physiology": ("physiology", "general-physiology", Decimal("0.85")),
    "biochemistry": ("biochemistry", "general-biochemistry", Decimal("0.85")),
    "chemistry": ("biochemistry", None, Decimal("0.40")),
    "genetics": ("biochemistry", "genetics", Decimal("0.60")),
    "pharmacology": ("pharmacology", "general-pharmacology", Decimal("0.85")),
    "cytology": ("pathology", "cytology", Decimal("0.70")),
    "pathological-anatomy": ("pathology", "pathological-anatomy", Decimal("0.85")),
    "pathology": ("pathology", "pathological-anatomy", Decimal("0.75")),
    "microbiology": ("microbiology", "general-microbiology", Decimal("0.85")),
    "immunology": ("microbiology", "immunology", Decimal("0.65")),
    "parasitology": ("microbiology", "parasitology", Decimal("0.80")),
    "forensic-medicine-and-toxicology": (
        "forensic-medicine",
        "forensic-medicine-toxicology",
        Decimal("0.90"),
    ),
    "epidemiology": ("community-medicine", "epidemiology", Decimal("0.80")),
    "occupational-medicine": (
        "community-medicine",
        "occupational-medicine",
        Decimal("0.80"),
    ),
    "medicine": ("general-medicine", None, Decimal("0.40")),
    "emergency-medicine": ("general-medicine", "emergency-medicine", Decimal("0.55")),
    "cardiology": ("general-medicine", "cardiology", Decimal("0.80")),
    "endocrinology-and-metabolism": (
        "general-medicine",
        "endocrinology-metabolism",
        Decimal("0.80"),
    ),
    "hematology": ("general-medicine", "hematology", Decimal("0.80")),
    "hepato-gastroenterology": (
        "general-medicine",
        "hepato-gastroenterology",
        Decimal("0.80"),
    ),
    "infectious-diseases": (
        "general-medicine",
        "infectious-diseases",
        Decimal("0.65"),
    ),
    "nephro-urology": ("general-medicine", "nephro-urology", Decimal("0.65")),
    "neurology": ("general-medicine", "neurology", Decimal("0.80")),
    "pulmonology": ("general-medicine", "pulmonology", Decimal("0.80")),
    "rheumatology": ("general-medicine", "rheumatology", Decimal("0.80")),
    "pediatrics": ("pediatrics", "general-pediatrics", Decimal("0.85")),
    "psychology": ("psychiatry", None, Decimal("0.40")),
    "psychiatry": ("psychiatry", "general-psychiatry", Decimal("0.85")),
    "dermatology": ("dermatology", "general-dermatology", Decimal("0.85")),
    "surgery": ("general-surgery", "general-surgery", Decimal("0.75")),
    "ophthalmology": ("ophthalmology", "general-ophthalmology", Decimal("0.85")),
    "otorhinolaryngology-ent": ("ent", "otorhinolaryngology", Decimal("0.90")),
    "gynecology-and-obstetrics": (
        "obstetrics-gynaecology",
        "gynaecology-obstetrics",
        Decimal("0.90"),
    ),
    "orthopedics": ("orthopedics", "general-orthopedics", Decimal("0.85")),
    "rehabilitation": ("orthopedics", "rehabilitation", Decimal("0.55")),
    "radiology": ("radiodiagnosis", "general-radiodiagnosis", Decimal("0.85")),
}


def _canonical_hash(value: Mapping[str, Any]) -> str:
    try:
        payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    except (TypeError, ValueError) as exc:
        raise ExternalCandidateImportError("Source row is not valid JSON data") from exc
    if len(payload.encode("utf-8")) > MAX_RECORD_BYTES:
        raise ExternalCandidateImportError("Source row exceeds the two-megabyte safety limit")
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _text(value: Any, field_name: str, *, required: bool = False, maximum: int = 500_000) -> str:
    if value is None:
        value = ""
    if not isinstance(value, str | int):
        raise ExternalCandidateImportError(f"'{field_name}' must be text")
    result = str(value).strip()
    if required and not result:
        raise ExternalCandidateImportError(f"'{field_name}' must be nonempty")
    if len(result) > maximum:
        raise ExternalCandidateImportError(f"'{field_name}' exceeds {maximum} characters")
    return result


def _safe_metadata(value: Any) -> dict[str, Any]:
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise ExternalCandidateImportError("'source_metadata' must be an object")
    encoded = json.dumps(value, sort_keys=True, ensure_ascii=False)
    if len(encoded.encode("utf-8")) > MAX_METADATA_BYTES:
        raise ExternalCandidateImportError("Source metadata exceeds 64 KB")
    return value


def _labels_from_answer(value: Any, available: set[str]) -> list[str]:
    if isinstance(value, list):
        labels = [str(label).strip().upper() for label in value]
    else:
        labels = re.findall(r"[A-J]", str(value or "").upper())
    labels = list(dict.fromkeys(labels))
    if not labels or not set(labels).issubset(available):
        raise ExternalCandidateImportError("Correct-answer labels are missing or invalid")
    return labels


def _normalized_options(
    values: list[Any], *, allow_blank_text: bool = False
) -> list[dict[str, str]]:
    if len(values) > 10:
        raise ExternalCandidateImportError("At most ten options may be staged")
    options: list[dict[str, str]] = []
    for index, value in enumerate(values):
        if isinstance(value, Mapping):
            label = _text(value.get("label") or chr(65 + index), "option.label", required=True)
            text = _text(
                value.get("text"),
                "option.text",
                required=not allow_blank_text,
                maximum=100_000,
            )
        else:
            label = chr(65 + index)
            text = _text(
                value,
                "option.text",
                required=not allow_blank_text,
                maximum=100_000,
            )
        options.append({"label": label.upper(), "text": text})
    if len({option["label"] for option in options}) != len(options):
        raise ExternalCandidateImportError("Option labels must be unique")
    return options


def _join_case_question(case: Any, question: Any) -> str:
    case_text = _text(case, "clinical_case", maximum=300_000)
    question_text = _text(question, "question", required=True, maximum=200_000)
    return f"{case_text}\n\n{question_text}" if case_text else question_text


def normalize_external_row(
    row: Mapping[str, Any],
    *,
    partition: DatasetPartition,
    row_index: int,
) -> NormalizedCandidate:
    if not isinstance(row, Mapping):
        raise ExternalCandidateImportError("Every source row must be an object")
    adapter = partition.adapter
    source_url = ""
    source_subject = ""
    source_domain = ""
    source_topic = ""
    source_concept = ""
    source_year = ""
    source_metadata: dict[str, Any] = {}
    answer_caveat = ""
    explanation = ""
    question_kind: str

    if adapter == "careqa":
        source_row_id = _text(row.get("unique_id"), "unique_id", required=True, maximum=255)
        stem = _text(row.get("question"), "question", required=True)
        options = _normalized_options([row.get(f"op{index}") for index in range(1, 5)])
        correct_position = row.get("cop")
        if isinstance(correct_position, bool) or not isinstance(correct_position, int):
            raise ExternalCandidateImportError("CareQA 'cop' must be an integer")
        if not 1 <= correct_position <= 4:
            raise ExternalCandidateImportError("CareQA 'cop' must be from 1 to 4")
        correct_labels = [chr(64 + correct_position)]
        question_kind = ExternalQuestionCandidate.QuestionKind.SINGLE_BEST_ANSWER
        source_subject = _text(row.get("category"), "category")
        source_domain = source_subject
        source_year = _text(row.get("year"), "year", maximum=32)
        source_metadata = _safe_metadata({"exam_id": row.get("exam_id")})
        answer_caveat = (
            "No reviewed rationale is supplied. English text is a machine translation reported "
            "as human-reviewed by the dataset authors and still requires local review."
        )
    elif adapter == "mediqal":
        source_row_id = _text(row.get("id"), "id", required=True, maximum=255)
        stem = _join_case_question(row.get("clinical_case"), row.get("question"))
        source_subject = _text(row.get("medical_subject"), "medical_subject")
        source_domain = source_subject
        source_metadata = _safe_metadata(
            {
                "task": row.get("task"),
                "question_type": row.get("question_type"),
                "cc_question_number": row.get("cc_question_number"),
            }
        )
        if partition.config == "oeq":
            options = []
            correct_labels = []
            explanation = _text(row.get("answer"), "answer", maximum=500_000)
            question_kind = ExternalQuestionCandidate.QuestionKind.OPEN_RESPONSE
            answer_caveat = "Open response; not compatible with the current NEET-PG SBA engine."
        else:
            options = _normalized_options(
                [row.get(f"answer_{letter}") for letter in "abcde"],
                allow_blank_text=True,
            )
            correct_labels = _labels_from_answer(
                row.get("correct_answers"), {option["label"] for option in options}
            )
            question_kind = (
                ExternalQuestionCandidate.QuestionKind.SINGLE_BEST_ANSWER
                if len(correct_labels) == 1
                else ExternalQuestionCandidate.QuestionKind.MULTIPLE_SELECT
            )
            answer_caveat = (
                "Five-option French item with no reviewed rationale; adaptation and independent "
                "clinical/item-writing review are mandatory before governed promotion."
            )
            if any(not option["text"] for option in options):
                answer_caveat += (
                    " The source row contains a blank option and is structurally incomplete."
                )
    elif adapter == "headqa":
        if _text(row.get("image"), "image"):
            raise ExternalCandidateImportError(
                "HEAD-QA image-dependent rows are metadata-only exclusions until image rights "
                "and complete visual context are reviewed"
            )
        row_id = row.get("source_row_id") or row.get("id")
        if row_id is None:
            row_id = f"{row.get('name', '')}:{row.get('year', '')}:{row.get('qid', row_index)}"
        source_row_id = _text(row_id, "source_row_id", required=True, maximum=255)
        stem = _text(row.get("qtext") or row.get("question"), "qtext", required=True)
        answers = row.get("answers") or row.get("options")
        if not isinstance(answers, list):
            raise ExternalCandidateImportError("HEAD-QA 'answers' must be a list")
        option_values = [
            answer.get("atext") if isinstance(answer, Mapping) else answer for answer in answers
        ]
        options = _normalized_options(option_values)
        correct = row.get("ra") if row.get("ra") is not None else row.get("correct_answer")
        if isinstance(correct, int):
            answer_ids = [answer.get("aid") for answer in answers if isinstance(answer, Mapping)]
            correct_index = answer_ids.index(correct) if correct in answer_ids else correct - 1
            if not 0 <= correct_index < len(options):
                raise ExternalCandidateImportError("HEAD-QA correct answer is outside its options")
            correct_labels = [options[correct_index]["label"]]
        else:
            correct_labels = _labels_from_answer(correct, {option["label"] for option in options})
        question_kind = ExternalQuestionCandidate.QuestionKind.SINGLE_BEST_ANSWER
        source_subject = _text(row.get("category"), "category")
        source_domain = source_subject
        source_year = _text(row.get("year"), "year", maximum=32)
        source_metadata = _safe_metadata({"exam_name": row.get("name"), "qid": row.get("qid")})
        answer_caveat = (
            "English translation and source-exam reuse require independent rights and clinical "
            "review; no reviewed rationale is supplied."
        )
    elif adapter == "medquad":
        source_row_id = _text(
            row.get("question_id") or row.get("source_row_id"),
            "question_id",
            required=True,
            maximum=255,
        )
        stem = _text(row.get("question"), "question", required=True)
        options = []
        correct_labels = []
        explanation = _text(row.get("answer"), "answer", maximum=500_000)
        if not explanation:
            raise ExternalCandidateImportError(
                "Canonical MedQuAD staging admits only answer-present learning pairs"
            )
        question_kind = ExternalQuestionCandidate.QuestionKind.QA_PAIR
        source_url = _text(row.get("document_url"), "document_url", maximum=1000)
        source_domain = _text(row.get("category"), "category")
        source_topic = _text(row.get("question_focus"), "question_focus")
        source_concept = _text(row.get("umls_cui"), "umls_cui")
        source_metadata = _safe_metadata(
            {
                "document_id": row.get("document_id"),
                "document_source": row.get("document_source"),
                "question_type": row.get("question_type"),
                "umls_semantic_types": row.get("umls_semantic_types"),
                "umls_semantic_group": row.get("umls_semantic_group"),
            }
        )
        answer_caveat = (
            "Consumer-health learning source only; not an assessment item. Agency attribution, "
            "currentness, medical accuracy, and source-level rights require human review."
        )
    elif adapter == "normalized":
        source_row_id = _text(row.get("source_row_id"), "source_row_id", required=True, maximum=255)
        stem = _text(row.get("stem"), "stem", required=True)
        raw_options = row.get("options") or []
        if not isinstance(raw_options, list):
            raise ExternalCandidateImportError("'options' must be a list")
        options = _normalized_options(raw_options)
        correct_labels = (
            _labels_from_answer(row.get("correct_labels"), {option["label"] for option in options})
            if options
            else []
        )
        explanation = _text(row.get("explanation") or row.get("answer"), "explanation")
        question_kind = _text(row.get("question_kind"), "question_kind", required=True)
        if question_kind not in ExternalQuestionCandidate.QuestionKind.values:
            raise ExternalCandidateImportError(f"Unknown question kind '{question_kind}'")
        source_url = _text(row.get("source_url"), "source_url", maximum=1000)
        taxonomy = row.get("taxonomy") or {}
        if not isinstance(taxonomy, Mapping):
            raise ExternalCandidateImportError("'taxonomy' must be an object")
        source_subject = _text(taxonomy.get("subject"), "taxonomy.subject")
        source_domain = _text(taxonomy.get("domain"), "taxonomy.domain")
        source_topic = _text(taxonomy.get("topic"), "taxonomy.topic")
        source_concept = _text(taxonomy.get("concept"), "taxonomy.concept")
        source_year = _text(row.get("source_year"), "source_year", maximum=32)
        source_metadata = _safe_metadata(row.get("source_metadata"))
        answer_caveat = _text(row.get("answer_caveat"), "answer_caveat")
    else:
        raise ExternalCandidateImportError(f"Unsupported adapter '{adapter}'")

    source_record_hash = _canonical_hash(row)
    content_hash = external_candidate_content_hash(
        stem=stem,
        options=options,
        correct_labels=correct_labels,
        explanation=explanation,
        question_kind=question_kind,
        language=partition.language,
        content_role=partition.content_role,
    )
    return NormalizedCandidate(
        source_row_id=source_row_id,
        source_row_index=row_index,
        source_record_hash=source_record_hash,
        stem=stem,
        options=options,
        correct_labels=correct_labels,
        explanation=explanation,
        question_kind=question_kind,
        language=partition.language,
        content_role=partition.content_role,
        content_hash=content_hash,
        source_url=source_url,
        source_subject=source_subject,
        source_domain=source_domain,
        source_topic=source_topic,
        source_concept=source_concept,
        source_year=source_year,
        source_metadata=source_metadata,
        answer_caveat=answer_caveat,
    )


class TaxonomyResolver:
    def __init__(self, taxonomy_map: Mapping[str, Any] | None = None):
        self.taxonomy_map = taxonomy_map or {}
        self.map_version = str(self.taxonomy_map.get("version", "builtin-v1"))
        self.subjects = {
            subject.code: subject
            for subject in Subject.objects.filter(
                is_current=True,
                is_active=True,
                exam_family__code="neet-pg",
                exam_family__is_current=True,
            )
        }
        self.domains = {
            (domain.subject_id, _key(value)): domain
            for domain in Domain.objects.filter(
                is_current=True, is_active=True, subject__in=self.subjects.values()
            ).select_related("subject")
            for value in (domain.code, domain.name)
        }
        self.topics = {
            (topic.subject_id, _key(value)): topic
            for topic in Topic.objects.filter(
                is_current=True, is_active=True, subject__in=self.subjects.values()
            ).select_related("domain")
            for value in (topic.code, topic.name)
        }
        self.concepts = {
            _key(value): concept
            for concept in Concept.objects.filter(
                is_current=True,
                is_active=True,
                topic__is_current=True,
                topic__is_active=True,
                topic__subject__in=self.subjects.values(),
            ).select_related("topic__domain", "topic__subject")
            for value in (concept.code, concept.name)
        }
        self.weightage = {
            entry.subject_id: entry
            for entry in WeightageEntry.objects.filter(
                is_current=True,
                profile__is_current=True,
                profile__is_published=True,
                profile__blueprint__is_current=True,
                profile__blueprint__is_published=True,
                profile__blueprint__exam_cycle__is_current=True,
                profile__blueprint__exam_cycle__is_published=True,
                profile__blueprint__exam_cycle__exam_family__code="neet-pg",
                profile__blueprint__exam_cycle__exam_family__is_current=True,
                subject__in=self.subjects.values(),
            ).select_related("profile", "subject")
        }

    def _override(self, section: str, value: str) -> str:
        mapping = self.taxonomy_map.get(section, {})
        if not isinstance(mapping, Mapping):
            return ""
        normalized = {_key(str(key)): str(target) for key, target in mapping.items()}
        return normalized.get(_key(value), "")

    def resolve(self, record: NormalizedCandidate) -> ResolvedMapping:
        subject: Subject | None = None
        domain: Domain | None = None
        topic: Topic | None = None
        concept: Concept | None = None
        confidence = Decimal("0")
        method = "unmapped"

        concept_target = self._override("concepts", record.source_concept)
        if concept_target:
            concept = self.concepts.get(_key(concept_target))
            if concept:
                topic = concept.topic
                domain = topic.domain
                subject = topic.subject
                confidence = Decimal("0.95")
                method = "explicit-taxonomy-map"

        subject_target = self._override("subjects", record.source_subject)
        domain_target = self._override("domains", record.source_domain)
        topic_target = self._override("topics", record.source_topic)
        if subject is None and subject_target:
            subject = self.subjects.get(subject_target)
            if subject:
                confidence = Decimal("0.75")
                method = "explicit-taxonomy-map"

        alias = SOURCE_TAXONOMY_ALIASES.get(_key(record.source_domain or record.source_subject))
        if subject is None and alias:
            subject = self.subjects.get(alias[0])
            confidence = alias[2] if subject else Decimal("0")
            method = "curated-source-alias-v1" if subject else "unmapped"
            domain_target = domain_target or alias[1] or ""

        if subject is None:
            source_key = _key(record.source_subject)
            subject = next(
                (
                    value
                    for code, value in self.subjects.items()
                    if source_key in {_key(code), _key(value.name)}
                ),
                None,
            )
            if subject:
                confidence = Decimal("0.70")
                method = "exact-local-subject-v1"

        if subject and domain is None:
            domain_key = _key(domain_target or record.source_domain)
            domain = self.domains.get((subject.pk, domain_key)) if domain_key else None
        if subject and topic is None:
            topic_key = _key(topic_target or record.source_topic)
            topic = self.topics.get((subject.pk, topic_key)) if topic_key else None
            if topic and domain is None:
                domain = topic.domain
        if concept is None and record.source_concept:
            candidate = self.concepts.get(_key(record.source_concept))
            if candidate and (subject is None or candidate.topic.subject_id == subject.pk):
                concept = candidate
                topic = candidate.topic
                domain = topic.domain
                subject = topic.subject
                confidence = max(confidence, Decimal("0.90"))
                method = "exact-local-concept-v1"

        if concept:
            status = ExternalQuestionCandidate.MappingStatus.AUTO_MAPPED
        elif subject:
            status = ExternalQuestionCandidate.MappingStatus.PARTIAL
        else:
            status = ExternalQuestionCandidate.MappingStatus.UNMAPPED
        return ResolvedMapping(
            subject=subject,
            domain=domain,
            topic=topic,
            concept=concept,
            weightage_entry=self.weightage.get(subject.pk) if subject else None,
            status=status,
            confidence=confidence,
            method=method,
            taxonomy_map_version=self.map_version,
        )


def resolve_allowed_partition(
    dataset_id: str,
    revision: str,
    config: str,
    split: str,
) -> tuple[AllowedDataset, DatasetPartition]:
    if collegedunia_blocked_question_origin(dataset_id) is not None:
        raise ExternalCandidateImportError(
            "The Collegedunia NEET-PG question-paper collection is explicitly blocked "
            "from question or answer ingestion"
        )
    if dataset_id == PREPP_NEETPG_2025_BLOCKED_DATASET_ID:
        raise ExternalCandidateImportError(
            "The supplied Prepp NEET-PG 2025 memory-based paper pair is explicitly blocked "
            "from question, answer, or image ingestion"
        )
    dataset = ALLOWED_DATASETS.get(dataset_id)
    if dataset is None:
        raise ExternalCandidateImportError(
            f"Dataset '{dataset_id}' is not allowlisted for external-content staging"
        )
    if not SHA40_RE.fullmatch(revision) or revision != dataset.revision:
        raise ExternalCandidateImportError(
            f"Revision '{revision}' is not the reviewed pinned revision for {dataset_id}"
        )
    partition = next(
        (value for value in dataset.partitions if value.config == config and value.split == split),
        None,
    )
    if partition is None:
        raise ExternalCandidateImportError(
            f"Partition {config}/{split} is not allowlisted for {dataset_id}"
        )
    return dataset, partition


def _snapshot_values(
    dataset: AllowedDataset,
    partition: DatasetPartition,
    *,
    source_file_sha256: str = "",
    source_file_locator: str = "",
    normalized_file_sha256: str = "",
    normalization_method: str = "",
) -> dict[str, Any]:
    manifest: dict[str, Any] = {
        "dataset_id": dataset.dataset_id,
        "revision": dataset.revision,
        "config": partition.config,
        "split": partition.split,
        "adapter": partition.adapter,
        "adapter_version": ADAPTER_VERSION,
        "language": partition.language,
        "content_role": partition.content_role,
        "expected_rows": partition.expected_rows,
        "dataset_card_license_name": dataset.dataset_card_license_name,
        "dataset_card_license_url": dataset.dataset_card_license_url,
        "dataset_card_license_assertion": dataset.dataset_card_license_assertion,
    }
    admission_report = dict(partition.admission_report)
    if admission_report:
        manifest["admission_report"] = admission_report
    manifest_hash = hashlib.sha256(
        json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return {
        **manifest,
        "dataset_url": (
            f"https://huggingface.co/datasets/{dataset.dataset_id}/tree/{dataset.revision}"
        ),
        "dataset_card_url": f"https://huggingface.co/datasets/{dataset.dataset_id}",
        "manifest_hash": manifest_hash,
        "source_file_sha256": source_file_sha256,
        "source_file_locator": source_file_locator,
        "normalized_file_sha256": normalized_file_sha256,
        "normalization_method": normalization_method,
        "admission_report": admission_report,
    }


def _get_or_create_snapshot(
    dataset: AllowedDataset,
    partition: DatasetPartition,
    *,
    source_file_sha256: str = "",
    source_file_locator: str = "",
    normalized_file_sha256: str = "",
    normalization_method: str = "",
) -> ExternalDatasetSnapshot:
    source_file_sha256 = source_file_sha256.strip().casefold()
    source_file_locator = source_file_locator.strip()
    normalized_file_sha256 = normalized_file_sha256.strip().casefold()
    normalization_method = normalization_method.strip()
    if source_file_sha256 and not SHA256_RE.fullmatch(source_file_sha256):
        raise ExternalCandidateImportError(
            "source_file_sha256 must be a lowercase SHA-256 hex digest"
        )
    if len(source_file_locator) > 1000:
        raise ExternalCandidateImportError("source_file_locator exceeds 1000 characters")
    if normalized_file_sha256 and not SHA256_RE.fullmatch(normalized_file_sha256):
        raise ExternalCandidateImportError(
            "normalized_file_sha256 must be a lowercase SHA-256 hex digest"
        )
    if len(normalization_method) > 255:
        raise ExternalCandidateImportError("normalization_method exceeds 255 characters")
    if normalization_method and normalization_method not in partition.allowed_normalization_methods:
        raise ExternalCandidateImportError(
            f"Normalization method '{normalization_method}' is not approved for "
            f"{partition.config}/{partition.split}"
        )
    if (
        source_file_sha256
        and partition.expected_source_file_sha256
        and source_file_sha256 != partition.expected_source_file_sha256
    ):
        raise ExternalCandidateImportError(
            "Source artifact does not match the pinned partition fingerprint"
        )
    if (
        normalized_file_sha256
        and partition.expected_normalized_file_sha256
        and normalized_file_sha256 != partition.expected_normalized_file_sha256
    ):
        raise ExternalCandidateImportError(
            "Normalized source file does not match the pinned partition fingerprint"
        )
    values = _snapshot_values(
        dataset,
        partition,
        source_file_sha256=source_file_sha256,
        source_file_locator=source_file_locator,
        normalized_file_sha256=normalized_file_sha256,
        normalization_method=normalization_method,
    )
    identity = {
        "dataset_id": dataset.dataset_id,
        "revision": dataset.revision,
        "config": partition.config,
        "split": partition.split,
    }
    snapshot = ExternalDatasetSnapshot.objects.filter(**identity).first()
    if snapshot:
        conflicts = [
            field
            for field, value in values.items()
            if field not in identity
            and not (
                field
                in {
                    "source_file_sha256",
                    "source_file_locator",
                    "normalized_file_sha256",
                    "normalization_method",
                }
                and not value
            )
            and bool(getattr(snapshot, field))
            and getattr(snapshot, field) != value
        ]
        if conflicts:
            raise ExternalCandidateImportError(
                "Existing dataset snapshot conflicts with the pinned manifest: "
                + ", ".join(conflicts)
            )
        update_fields: list[str] = []
        if source_file_sha256 and not snapshot.source_file_sha256:
            snapshot.source_file_sha256 = source_file_sha256
            update_fields.append("source_file_sha256")
        if source_file_locator and not snapshot.source_file_locator:
            snapshot.source_file_locator = source_file_locator
            update_fields.append("source_file_locator")
        if normalized_file_sha256 and not snapshot.normalized_file_sha256:
            snapshot.normalized_file_sha256 = normalized_file_sha256
            update_fields.append("normalized_file_sha256")
        if normalization_method and not snapshot.normalization_method:
            snapshot.normalization_method = normalization_method
            update_fields.append("normalization_method")
        if update_fields:
            snapshot.save_base(update_fields=(*update_fields, "updated_at"))
        return snapshot
    snapshot = ExternalDatasetSnapshot(
        **values,
        rights_status=ContentSource.RightsStatus.PENDING,
    )
    snapshot.save_base(force_insert=True)
    return snapshot


def _new_candidate(
    record: NormalizedCandidate, mapping: ResolvedMapping
) -> ExternalQuestionCandidate:
    candidate = ExternalQuestionCandidate(
        content_role=record.content_role,
        question_kind=record.question_kind,
        language=record.language,
        stem=record.stem,
        options=record.options,
        correct_labels=record.correct_labels,
        explanation=record.explanation,
        stem_fingerprint=stem_fingerprint(record.stem),
        content_hash=record.content_hash,
        status=ExternalQuestionCandidate.Status.QUARANTINED,
        mapped_subject=mapping.subject,
        mapped_domain=mapping.domain,
        mapped_topic=mapping.topic,
        mapped_concept=mapping.concept,
        mapped_weightage_entry=mapping.weightage_entry,
        mapping_status=mapping.status,
        mapping_confidence=mapping.confidence,
        mapping_method=mapping.method,
        taxonomy_map_version=mapping.taxonomy_map_version,
    )
    candidate.clean()
    return candidate


def _mapping_signature(mapping: ResolvedMapping) -> tuple[Any, ...]:
    return (
        mapping.subject.pk if mapping.subject else None,
        mapping.domain.pk if mapping.domain else None,
        mapping.topic.pk if mapping.topic else None,
        mapping.concept.pk if mapping.concept else None,
        mapping.weightage_entry.pk if mapping.weightage_entry else None,
    )


def _candidate_mapping_signature(candidate: ExternalQuestionCandidate) -> tuple[Any, ...]:
    return (
        candidate.mapped_subject_id,
        candidate.mapped_domain_id,
        candidate.mapped_topic_id,
        candidate.mapped_concept_id,
        candidate.mapped_weightage_entry_id,
    )


def _consolidate_mappings(values: list[ResolvedMapping]) -> ResolvedMapping:
    first = values[0]
    if all(_mapping_signature(value) == _mapping_signature(first) for value in values[1:]):
        return first
    return ResolvedMapping(
        subject=None,
        domain=None,
        topic=None,
        concept=None,
        weightage_entry=None,
        status=ExternalQuestionCandidate.MappingStatus.NEEDS_REVIEW,
        confidence=Decimal("0"),
        method="conflicting-source-taxonomy-v1",
        taxonomy_map_version=first.taxonomy_map_version,
    )


def _mark_existing_mapping_conflict(candidate: ExternalQuestionCandidate) -> None:
    if candidate.mapping_status in {
        ExternalQuestionCandidate.MappingStatus.HUMAN_REVIEWED,
        ExternalQuestionCandidate.MappingStatus.REJECTED,
    }:
        return
    candidate.mapped_subject = None
    candidate.mapped_domain = None
    candidate.mapped_topic = None
    candidate.mapped_concept = None
    candidate.mapped_weightage_entry = None
    candidate.mapping_status = ExternalQuestionCandidate.MappingStatus.NEEDS_REVIEW
    candidate.mapping_confidence = Decimal("0")
    candidate.mapping_method = "conflicting-source-taxonomy-v1"
    candidate.save_base(
        update_fields=(
            "mapped_subject",
            "mapped_domain",
            "mapped_topic",
            "mapped_concept",
            "mapped_weightage_entry",
            "mapping_status",
            "mapping_confidence",
            "mapping_method",
            "updated_at",
        )
    )


def _persist_batch(
    *,
    snapshot: ExternalDatasetSnapshot,
    records: list[NormalizedCandidate],
    resolver: TaxonomyResolver,
    result: ExternalImportResult,
) -> None:
    if not records:
        return
    row_ids = [record.source_row_id for record in records]
    existing_rows = {
        value.source_row_id: value
        for value in ExternalCandidateProvenance.objects.filter(
            snapshot=snapshot, source_row_id__in=row_ids
        )
    }
    row_indices = [
        record.source_row_index for record in records if record.source_row_index is not None
    ]
    existing_indices = {
        value.source_row_index: value
        for value in ExternalCandidateProvenance.objects.filter(
            snapshot=snapshot, source_row_index__in=row_indices
        )
    }
    novel: list[NormalizedCandidate] = []
    seen_rows: dict[str, str] = {}
    for record in records:
        indexed_row = existing_indices.get(record.source_row_index)
        if indexed_row and indexed_row.source_row_id != record.source_row_id:
            result.source_identity_conflicts += 1
            result.add_error(
                index=record.source_row_index or 0,
                row_id=record.source_row_id,
                error=(
                    "Pinned dataset row index already belongs to a different source row; "
                    "stage the complete artifact or a new dataset revision"
                ),
            )
            continue
        existing = existing_rows.get(record.source_row_id)
        if existing:
            if existing.source_record_hash == record.source_record_hash:
                result.skipped += 1
            else:
                result.source_identity_conflicts += 1
                result.add_error(
                    index=record.source_row_index or 0,
                    row_id=record.source_row_id,
                    error=(
                        "Pinned dataset row identity already exists with different content; "
                        "stage a new dataset revision"
                    ),
                )
            continue
        prior_hash = seen_rows.get(record.source_row_id)
        if prior_hash is not None:
            if prior_hash == record.source_record_hash:
                result.skipped += 1
            else:
                result.source_identity_conflicts += 1
                result.add_error(
                    index=record.source_row_index or 0,
                    row_id=record.source_row_id,
                    error="Duplicate source row ID has conflicting content within this batch",
                )
            continue
        seen_rows[record.source_row_id] = record.source_record_hash
        novel.append(record)

    if not novel:
        return
    content_hashes = {record.content_hash for record in novel}
    candidates = {
        value.content_hash: value
        for value in ExternalQuestionCandidate.objects.filter(content_hash__in=content_hashes)
    }
    resolved_mappings: dict[str, list[ResolvedMapping]] = {}
    for record in novel:
        resolved_mappings.setdefault(record.content_hash, []).append(resolver.resolve(record))
    mappings = {
        content_hash: _consolidate_mappings(values)
        for content_hash, values in resolved_mappings.items()
    }
    new_objects: dict[str, ExternalQuestionCandidate] = {}
    for record in novel:
        if record.content_hash not in candidates and record.content_hash not in new_objects:
            new_objects[record.content_hash] = _new_candidate(record, mappings[record.content_hash])
    candidate_queryset: QuerySet[ExternalQuestionCandidate] = QuerySet(
        model=ExternalQuestionCandidate,
        using=snapshot._state.db or "default",
    )
    candidate_queryset.bulk_create(
        list(new_objects.values()),
        batch_size=500,
    )
    candidates.update(new_objects)
    result.candidates_created += len(new_objects)

    for content_hash, candidate in candidates.items():
        if content_hash in new_objects:
            continue
        consolidated = mappings.get(content_hash)
        if consolidated is None:
            continue
        if _candidate_mapping_signature(candidate) != _mapping_signature(consolidated):
            _mark_existing_mapping_conflict(candidate)
            mappings[content_hash] = ResolvedMapping(
                subject=None,
                domain=None,
                topic=None,
                concept=None,
                weightage_entry=None,
                status=ExternalQuestionCandidate.MappingStatus.NEEDS_REVIEW,
                confidence=Decimal("0"),
                method="conflicting-source-taxonomy-v1",
                taxonomy_map_version=consolidated.taxonomy_map_version,
            )

    seen_content: set[str] = set()
    provenances: list[ExternalCandidateProvenance] = []
    for record in novel:
        candidate = candidates[record.content_hash]
        mapping = mappings[record.content_hash]
        is_duplicate = record.content_hash not in new_objects or record.content_hash in seen_content
        if is_duplicate:
            result.deduplicated += 1
        seen_content.add(record.content_hash)
        provenances.append(
            ExternalCandidateProvenance(
                snapshot=snapshot,
                candidate=candidate,
                source_row_id=record.source_row_id,
                source_row_index=record.source_row_index,
                source_record_hash=record.source_record_hash,
                source_url=record.source_url,
                source_subject=record.source_subject,
                source_domain=record.source_domain,
                source_topic=record.source_topic,
                source_concept=record.source_concept,
                source_year=record.source_year,
                source_metadata=record.source_metadata,
                answer_caveat=record.answer_caveat,
            )
        )
        if mapping.status == ExternalQuestionCandidate.MappingStatus.UNMAPPED:
            result.unmapped += 1
        elif mapping.status == ExternalQuestionCandidate.MappingStatus.AUTO_MAPPED:
            result.fully_auto_mapped += 1
        else:
            result.partially_mapped += 1
    provenance_queryset: QuerySet[ExternalCandidateProvenance] = QuerySet(
        model=ExternalCandidateProvenance,
        using=snapshot._state.db or "default",
    )
    provenance_queryset.bulk_create(
        provenances,
        batch_size=500,
    )
    result.provenances_created += len(provenances)


def _chunks(values: Iterable[Mapping[str, Any]], size: int) -> Iterator[list[Mapping[str, Any]]]:
    chunk: list[Mapping[str, Any]] = []
    for value in values:
        chunk.append(value)
        if len(chunk) >= size:
            yield chunk
            chunk = []
    if chunk:
        yield chunk


def stage_external_records(
    records: Iterable[Mapping[str, Any]],
    *,
    dataset_id: str,
    revision: str,
    config: str,
    split: str,
    batch_size: int = 500,
    dry_run: bool = False,
    stop_on_error: bool = False,
    taxonomy_map: Mapping[str, Any] | None = None,
    source_file_sha256: str = "",
    source_file_locator: str = "",
    normalized_file_sha256: str = "",
    normalization_method: str = "",
) -> ExternalImportResult:
    if not 1 <= batch_size <= 5000:
        raise ExternalCandidateImportError("batch_size must be from 1 to 5000")
    dataset, partition = resolve_allowed_partition(dataset_id, revision, config, split)
    result = ExternalImportResult(dry_run=dry_run)

    def process() -> None:
        snapshot = _get_or_create_snapshot(
            dataset,
            partition,
            source_file_sha256=source_file_sha256,
            source_file_locator=source_file_locator,
            normalized_file_sha256=normalized_file_sha256,
            normalization_method=normalization_method,
        )
        resolver = TaxonomyResolver(taxonomy_map)
        next_index = 0
        for raw_batch in _chunks(records, batch_size):
            normalized: list[NormalizedCandidate] = []
            for row in raw_batch:
                row_index = next_index
                next_index += 1
                result.processed += 1
                try:
                    normalized.append(
                        normalize_external_row(row, partition=partition, row_index=row_index)
                    )
                except (ExternalCandidateImportError, TypeError, ValueError) as exc:
                    row_id = str(row.get("source_row_id") or row.get("id") or "")
                    result.add_error(index=row_index, row_id=row_id, error=str(exc))
                    if stop_on_error:
                        raise ExternalCandidateImportError(str(exc)) from exc
            if normalized:
                with transaction.atomic():
                    _persist_batch(
                        snapshot=snapshot,
                        records=normalized,
                        resolver=resolver,
                        result=result,
                    )
                result.batches += 1

    if dry_run:
        with transaction.atomic():
            process()
            transaction.set_rollback(True)
    else:
        process()
    return result


def iter_json_records(path: str | Path) -> Iterator[Mapping[str, Any]]:
    source_path = Path(path)
    if source_path.suffix.casefold() in {".jsonl", ".ndjson"}:
        with source_path.open(encoding="utf-8") as handle:
            for line_number, line in enumerate(handle, start=1):
                if not line.strip():
                    continue
                try:
                    record = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise ExternalCandidateImportError(
                        f"Invalid JSONL at line {line_number}: {exc}"
                    ) from exc
                if not isinstance(record, dict):
                    raise ExternalCandidateImportError(f"JSONL line {line_number} is not an object")
                yield record
        return
    with source_path.open(encoding="utf-8") as handle:
        payload = json.load(handle)
    if isinstance(payload, Mapping) and "rows" in payload:
        payload = payload["rows"]
    if not isinstance(payload, list):
        raise ExternalCandidateImportError("JSON must contain an array or a 'rows' array")
    for index, record in enumerate(payload):
        if not isinstance(record, dict):
            raise ExternalCandidateImportError(f"JSON row {index} is not an object")
        yield record


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def preflight_external_records(
    records: Iterable[Mapping[str, Any]],
    *,
    partition: DatasetPartition,
    expected_rows: int | None,
    allow_count_mismatch: bool = False,
) -> list[Mapping[str, Any]]:
    """Validate every row and source identity before the first database write."""

    materialized = list(records)
    if (
        expected_rows is not None
        and len(materialized) != expected_rows
        and not allow_count_mismatch
    ):
        raise ExternalCandidateImportError(
            f"{partition.config}/{partition.split} contains {len(materialized)} rows; "
            f"expected {expected_rows}"
        )
    source_id_hashes: dict[str, str] = {}
    for index, row in enumerate(materialized):
        normalized = normalize_external_row(row, partition=partition, row_index=index)
        prior_hash = source_id_hashes.get(normalized.source_row_id)
        if prior_hash is not None:
            qualifier = (
                "with conflicting content" if prior_hash != normalized.source_record_hash else ""
            )
            raise ExternalCandidateImportError(
                f"Duplicate source row ID '{normalized.source_row_id}' {qualifier}".rstrip()
            )
        source_id_hashes[normalized.source_row_id] = normalized.source_record_hash
    return materialized


def load_taxonomy_map(path: str | Path | None) -> Mapping[str, Any] | None:
    if path is None:
        return None
    with Path(path).open(encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, dict):
        raise ExternalCandidateImportError("Taxonomy map must be a JSON object")
    return payload


def _open_pinned_response(
    url: str, *, revision: str, timeout: float
) -> tuple[httpx.Client, httpx.Response, str]:
    client = httpx.Client(follow_redirects=False, timeout=timeout)
    current = url
    commit_proven = False
    try:
        for _ in range(6):
            parsed = urlparse(current)
            if parsed.scheme != "https" or parsed.hostname not in HF_ALLOWED_HOSTS:
                raise ExternalCandidateImportError(
                    "Remote redirect left the strict HF host allowlist"
                )
            response = client.send(client.build_request("GET", current), stream=True)
            commit = response.headers.get("x-repo-commit")
            if commit and commit != revision:
                response.close()
                raise ExternalCandidateImportError(
                    "HF response commit does not match pinned revision"
                )
            commit_proven = commit_proven or commit == revision
            if response.status_code in {301, 302, 303, 307, 308}:
                location = response.headers.get("location")
                response.close()
                if not location:
                    raise ExternalCandidateImportError("HF redirect omitted its destination")
                current = urljoin(current, location)
                continue
            response.raise_for_status()
            if not commit_proven:
                response.close()
                raise ExternalCandidateImportError(
                    "HF redirect chain did not prove the pinned revision"
                )
            content_length = int(response.headers.get("content-length", "0") or 0)
            if content_length > MAX_REMOTE_FILE_BYTES:
                response.close()
                raise ExternalCandidateImportError("Remote source file exceeds 100 MB")
            return client, response, current
        raise ExternalCandidateImportError("Too many HF redirects")
    except Exception:
        client.close()
        raise


def load_pinned_hf_records(
    *,
    dataset_id: str,
    revision: str,
    config: str,
    split: str,
    timeout: float = 60,
) -> tuple[list[Mapping[str, Any]], str, str]:
    dataset, partition = resolve_allowed_partition(dataset_id, revision, config, split)
    if not partition.remote_path or not partition.remote_format:
        raise ExternalCandidateImportError(
            f"{dataset_id} {config}/{split} requires a normalized local JSON/JSONL source"
        )
    path = "/".join(quote(segment, safe="") for segment in partition.remote_path.split("/"))
    url = (
        f"https://huggingface.co/datasets/{quote(dataset.dataset_id, safe='/')}/resolve/"
        f"{dataset.revision}/{path}"
    )
    if partition.remote_format not in {"jsonl", "json-array"}:
        raise ExternalCandidateImportError(
            f"{partition.remote_format} sources require an audited local conversion; "
            "use import_external_candidates with the original source-file SHA-256"
        )
    client, response, resolved_url = _open_pinned_response(url, revision=revision, timeout=timeout)
    received = 0
    try:
        chunks: list[bytes] = []
        for chunk in response.iter_bytes():
            received += len(chunk)
            if received > MAX_REMOTE_FILE_BYTES:
                raise ExternalCandidateImportError("Remote source file exceeded 100 MB")
            chunks.append(chunk)
        source_bytes = b"".join(chunks)
        source_hash = hashlib.sha256(source_bytes).hexdigest()
        if partition.remote_format == "jsonl":
            records: list[Mapping[str, Any]] = []
            for line_number, line in enumerate(source_bytes.splitlines(), start=1):
                if not line.strip():
                    continue
                try:
                    value = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise ExternalCandidateImportError(
                        f"Pinned JSONL line {line_number} is invalid: {exc}"
                    ) from exc
                if not isinstance(value, dict):
                    raise ExternalCandidateImportError(
                        f"Pinned JSONL line {line_number} is not an object"
                    )
                records.append(value)
            return records, source_hash, url
        try:
            payload = json.loads(source_bytes)
        except json.JSONDecodeError as exc:
            raise ExternalCandidateImportError(f"Pinned JSON array is invalid: {exc}") from exc
        if not isinstance(payload, list):
            raise ExternalCandidateImportError("Pinned JSON source is not an array")
        if any(not isinstance(value, dict) for value in payload):
            raise ExternalCandidateImportError("Pinned JSON source contains a non-object row")
        return payload, source_hash, url
    finally:
        response.close()
        client.close()


def iter_pinned_hf_records(
    *,
    dataset_id: str,
    revision: str,
    config: str,
    split: str,
    timeout: float = 60,
) -> Iterator[Mapping[str, Any]]:
    records, _, _ = load_pinned_hf_records(
        dataset_id=dataset_id,
        revision=revision,
        config=config,
        split=split,
        timeout=timeout,
    )
    yield from records


def _assert_snapshot_complete_for_rights(snapshot: ExternalDatasetSnapshot) -> None:
    missing = [
        field
        for field in (
            "source_file_sha256",
            "source_file_locator",
            "normalized_file_sha256",
            "normalization_method",
        )
        if not getattr(snapshot, field)
    ]
    if missing:
        raise ExternalCandidateImportError(
            "Dataset artifact/conversion evidence is incomplete: " + ", ".join(missing)
        )
    if not SHA256_RE.fullmatch(snapshot.source_file_sha256) or not SHA256_RE.fullmatch(
        snapshot.normalized_file_sha256
    ):
        raise ExternalCandidateImportError("Dataset artifact fingerprints are not valid SHA-256")
    if not snapshot.source_file_locator.startswith(("https://", "repo://")):
        raise ExternalCandidateImportError(
            "Dataset source locator must be a durable HTTPS or governed repository locator"
        )
    if snapshot.dataset_id not in ALLOWED_DATASETS:
        raise ExternalCandidateImportError(
            "Dataset snapshot is no longer in the reviewed allowlist"
        )
    _, partition = resolve_allowed_partition(
        snapshot.dataset_id,
        snapshot.revision,
        snapshot.config,
        snapshot.split,
    )
    if snapshot.normalization_method not in partition.allowed_normalization_methods:
        raise ExternalCandidateImportError(
            "Dataset normalization method is not the pinned reviewed procedure"
        )
    if (
        partition.expected_source_file_sha256
        and snapshot.source_file_sha256 != partition.expected_source_file_sha256
    ):
        raise ExternalCandidateImportError(
            "Dataset source artifact does not match its pinned fingerprint"
        )
    if (
        partition.expected_normalized_file_sha256
        and snapshot.normalized_file_sha256 != partition.expected_normalized_file_sha256
    ):
        raise ExternalCandidateImportError(
            "Dataset normalized artifact does not match its pinned fingerprint"
        )
    if snapshot.expected_rows is None:
        raise ExternalCandidateImportError("Dataset admission count is not pinned")
    actual_rows = snapshot.candidate_provenances.count()
    if actual_rows != snapshot.expected_rows:
        raise ExternalCandidateImportError(
            f"Dataset admission is incomplete: {actual_rows} rows staged; "
            f"expected {snapshot.expected_rows}"
        )
    report = snapshot.admission_report or {}
    if report:
        if report != dict(partition.admission_report):
            raise ExternalCandidateImportError(
                "Dataset exclusion report does not match the reviewed partition policy"
            )
        required = {
            "source_rows_observed",
            "admitted_rows",
            "excluded_rows",
            "exclusion_reason",
            "exclusion_manifest_sha256",
            "exclusion_manifest_locator",
        }
        if not required.issubset(report):
            raise ExternalCandidateImportError("Dataset exclusion evidence is incomplete")
        source_rows = int(report["source_rows_observed"])
        admitted_rows = int(report["admitted_rows"])
        excluded_rows = int(report["excluded_rows"])
        if admitted_rows != snapshot.expected_rows or source_rows != admitted_rows + excluded_rows:
            raise ExternalCandidateImportError(
                "Dataset exclusion counts are internally inconsistent"
            )
        if excluded_rows < 1 or not str(report["exclusion_reason"]).strip():
            raise ExternalCandidateImportError("Dataset exclusion reason/count is invalid")
        if not SHA256_RE.fullmatch(str(report["exclusion_manifest_sha256"])):
            raise ExternalCandidateImportError("Dataset exclusion manifest SHA-256 is invalid")
        if not str(report["exclusion_manifest_locator"]).strip():
            raise ExternalCandidateImportError("Dataset exclusion manifest locator is missing")
        expected_normalized = str(report.get("expected_normalized_file_sha256", ""))
        if expected_normalized and expected_normalized != snapshot.normalized_file_sha256:
            raise ExternalCandidateImportError(
                "Dataset exclusion report does not bind the staged normalized artifact"
            )
        full_manifest_sha = str(report.get("full_manifest_sha256", ""))
        if full_manifest_sha:
            manifest_path = (
                Path(__file__).resolve().parents[1] / "data" / "headqa_image_exclusions.jsonl"
            )
            if not manifest_path.exists() or sha256_file(manifest_path) != full_manifest_sha:
                raise ExternalCandidateImportError(
                    "Governed exclusion manifest is missing or has a fingerprint mismatch"
                )


def _assert_current_approved_rights_decision(
    snapshot: ExternalDatasetSnapshot,
) -> ExternalDatasetRightsDecision:
    decision = snapshot.rights_decisions.order_by("-decided_at", "-created_at", "-pk").first()
    if decision is None or decision.decision != ContentSource.RightsStatus.APPROVED:
        raise ExternalCandidateImportError("A current append-only rights approval is required")
    today = timezone.localdate()
    if decision.expires_at and decision.expires_at < today:
        raise ExternalCandidateImportError("The current external rights approval has expired")
    if decision.recheck_at and decision.recheck_at < today:
        raise ExternalCandidateImportError("The current external rights approval requires recheck")
    if not decision.approved_scope.strip() or not decision.takedown_contact.strip():
        raise ExternalCandidateImportError("Current rights scope/takedown metadata is incomplete")
    projection_matches = (
        snapshot.rights_provenance == decision.provenance_basis
        and snapshot.rights_holder == decision.rights_holder
        and snapshot.rights_license_name == decision.license_name
        and snapshot.rights_license_url == decision.license_url
        and snapshot.rights_attribution == decision.attribution
        and snapshot.rights_change_disclosure == decision.change_disclosure
        and snapshot.rights_publisher == decision.publisher
        and snapshot.rights_source_updated_at == decision.source_updated_at
        and snapshot.rights_notes == decision.notes
    )
    if not projection_matches:
        raise ExternalCandidateImportError("Snapshot rights projection does not match its decision")
    return decision


_RIGHTS_CAPABILITY_FIELDS = (
    "permits_internal_review_storage",
    "permits_derivative_creation",
    "permits_translation",
    "permits_commercial_learner_delivery",
    "permits_external_processor",
)

_RIGHTS_MATERIAL_FIELDS = (
    "provenance_basis",
    "rights_holder",
    "license_name",
    "license_url",
    "publisher",
    "attribution",
    "change_disclosure",
    "approved_scope",
    *_RIGHTS_CAPABILITY_FIELDS,
    "source_updated_at",
    "takedown_contact",
    "notes",
)


def _material_rights_terms(
    value: Mapping[str, Any] | ExternalDatasetRightsDecision,
) -> tuple[Any, ...]:
    if isinstance(value, Mapping):
        return tuple(value[field] for field in _RIGHTS_MATERIAL_FIELDS)
    return tuple(getattr(value, field) for field in _RIGHTS_MATERIAL_FIELDS)


def _serialized_material_rights_terms(
    value: Mapping[str, Any] | ExternalDatasetRightsDecision,
) -> dict[str, Any]:
    if isinstance(value, Mapping):
        payload = {field: value[field] for field in _RIGHTS_MATERIAL_FIELDS}
    else:
        payload = {field: getattr(value, field) for field in _RIGHTS_MATERIAL_FIELDS}
    source_updated_at = payload["source_updated_at"]
    payload["source_updated_at"] = source_updated_at.isoformat() if source_updated_at else ""
    return payload


def _assert_adaptation_rights_capabilities(
    decision: ExternalDatasetRightsDecision,
    *,
    transformation_method: str,
) -> None:
    if not decision.permits_derivative_creation:
        raise ExternalCandidateImportError(
            "Current external rights do not explicitly permit derivative creation"
        )
    if (
        transformation_method
        in {
            ExternalCandidateAdaptation.TransformationMethod.TRANSLATION,
            ExternalCandidateAdaptation.TransformationMethod.COMBINED,
        }
        and not decision.permits_translation
    ):
        raise ExternalCandidateImportError(
            "Current external rights do not explicitly permit translation"
        )


@transaction.atomic
def create_candidate_adaptation(
    *,
    candidate: ExternalQuestionCandidate,
    provenance: ExternalCandidateProvenance,
    payload: Mapping[str, Any],
    authored_by: str,
    transformation_method: str,
    transformation_version: str,
    transformation_notes: str,
    idempotency_key: str,
) -> ExternalCandidateAdaptation:
    idempotency_key = idempotency_key.strip()
    if not idempotency_key:
        raise ExternalCandidateImportError("Adaptation idempotency key is required")
    request_payload = {
        "authored_by": authored_by.strip(),
        "candidate_id": str(candidate.pk),
        "payload": payload,
        "provenance_id": str(provenance.pk),
        "transformation_method": transformation_method,
        "transformation_notes": transformation_notes.strip(),
        "transformation_version": transformation_version.strip(),
    }
    try:
        request_fingerprint = hashlib.sha256(
            json.dumps(
                request_payload,
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
            ).encode()
        ).hexdigest()
    except (TypeError, ValueError) as exc:
        raise ExternalCandidateImportError(
            "Adaptation payload must be canonical JSON data"
        ) from exc
    existing = ExternalCandidateAdaptation.objects.filter(idempotency_key=idempotency_key).first()
    if existing:
        if existing.request_fingerprint != request_fingerprint:
            raise ExternalCandidateImportError(
                "Adaptation idempotency key was used for a different request"
            )
        return existing
    candidate = ExternalQuestionCandidate.objects.select_for_update().get(pk=candidate.pk)
    provenance = (
        ExternalCandidateProvenance.objects.select_for_update()
        .select_related("snapshot")
        .get(pk=provenance.pk)
    )
    if provenance.candidate_id != candidate.pk:
        raise ExternalCandidateImportError("Selected provenance does not belong to the candidate")
    if candidate.mapping_status != ExternalQuestionCandidate.MappingStatus.HUMAN_REVIEWED:
        raise ExternalCandidateImportError("Human-reviewed complete taxonomy mapping is required")
    if not candidate.mapped_concept_id or not candidate.mapped_weightage_entry_id:
        raise ExternalCandidateImportError("Concept and current weightage mapping are required")
    if candidate.question_kind != ExternalQuestionCandidate.QuestionKind.SINGLE_BEST_ANSWER:
        raise ExternalCandidateImportError("Only source single-best-answer rows may be adapted")
    if len(candidate.correct_labels) != 1:
        raise ExternalCandidateImportError("Source row must have exactly one preserved key")
    normalized_source_options = [
        normalize_stem(str(option.get("text", ""))) for option in candidate.options
    ]
    if any(not value for value in normalized_source_options):
        raise ExternalCandidateImportError(
            "Source rows with blank options cannot enter the adaptation workflow"
        )
    if len(normalized_source_options) != len(set(normalized_source_options)):
        raise ExternalCandidateImportError(
            "Source rows with normalized-duplicate options cannot enter the adaptation workflow"
        )
    _assert_snapshot_complete_for_rights(provenance.snapshot)
    rights_decision = _assert_current_approved_rights_decision(provenance.snapshot)
    _assert_adaptation_rights_capabilities(
        rights_decision,
        transformation_method=transformation_method,
    )
    latest = candidate.adaptations.select_for_update().order_by("-revision_number").first()
    adaptation = ExternalCandidateAdaptation(
        candidate=candidate,
        provenance=provenance,
        revision_number=(latest.revision_number if latest else 0) + 1,
        parent=latest,
        target_language=str(payload.get("target_language", "en")).strip().casefold(),
        stem=str(payload.get("stem", "")).strip(),
        options=payload.get("options") or [],
        correct_label=str(payload.get("correct_label", "")).strip().upper(),
        explanation=str(payload.get("explanation", "")).strip(),
        option_lineage=payload.get("option_lineage") or {},
        transformation_method=transformation_method,
        transformation_version=transformation_version.strip(),
        transformation_notes=transformation_notes.strip(),
        evidence_citations=payload.get("evidence_citations") or [],
        mapped_concept=candidate.mapped_concept,
        mapped_weightage_entry=candidate.mapped_weightage_entry,
        taxonomy_map_version=candidate.taxonomy_map_version,
        source_candidate_hash=candidate.content_hash,
        source_record_hash=provenance.source_record_hash,
        idempotency_key=idempotency_key,
        request_fingerprint=request_fingerprint,
        authored_by=authored_by.strip(),
        authored_at=timezone.now(),
    )
    adaptation.full_clean(exclude=("payload_hash",))
    adaptation.correct_label = adaptation.correct_label.strip().upper()
    adaptation.payload_hash = adaptation.computed_payload_hash()
    adaptation.save_base(force_insert=True)
    candidate.status = ExternalQuestionCandidate.Status.EDITORIAL_REVIEW
    candidate.save_base(update_fields=("status", "updated_at"))
    return adaptation


@transaction.atomic
def record_adaptation_decision(
    *,
    adaptation: ExternalCandidateAdaptation,
    gate: str,
    decision: str,
    reviewer: str,
    notes: str,
    idempotency_key: str,
) -> ExternalCandidateAdaptationDecision:
    adaptation = (
        ExternalCandidateAdaptation.objects.select_for_update()
        .select_related("candidate")
        .get(pk=adaptation.pk)
    )
    reviewer = reviewer.strip()
    notes = notes.strip()
    idempotency_key = idempotency_key.strip()
    if gate not in ExternalCandidateAdaptationDecision.Gate.values:
        raise ExternalCandidateImportError("Unknown adaptation review gate")
    if decision not in {ReviewStatus.APPROVED, ReviewStatus.REJECTED}:
        raise ExternalCandidateImportError("Adaptation decision must be APPROVED or REJECTED")
    if not reviewer or not notes or not idempotency_key:
        raise ExternalCandidateImportError("Reviewer, notes, and idempotency key are required")
    if adaptation.computed_payload_hash() != adaptation.payload_hash:
        raise ExternalCandidateImportError(
            "Adaptation payload hash no longer matches stored content"
        )
    fingerprint_payload = {
        "adaptation_id": str(adaptation.pk),
        "content_hash": adaptation.payload_hash,
        "decision": decision,
        "gate": gate,
        "notes": notes,
        "reviewer": reviewer,
    }
    fingerprint = hashlib.sha256(
        json.dumps(fingerprint_payload, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    existing_key = ExternalCandidateAdaptationDecision.objects.filter(
        idempotency_key=idempotency_key
    ).first()
    if existing_key:
        if existing_key.request_fingerprint != fingerprint:
            raise ExternalCandidateImportError(
                "Adaptation idempotency key was used for a different decision"
            )
        return existing_key
    if adaptation.decisions.filter(gate=gate).exists():
        raise ExternalCandidateImportError(
            "This immutable adaptation revision already has a decision for that gate"
        )
    if reviewer.casefold() == adaptation.authored_by.casefold():
        raise ExternalCandidateImportError("Adaptation author cannot approve their own work")
    editor = adaptation.decisions.filter(
        gate=ExternalCandidateAdaptationDecision.Gate.EDITOR,
        decision=ReviewStatus.APPROVED,
    ).first()
    if gate == ExternalCandidateAdaptationDecision.Gate.INDEPENDENT:
        if editor is None:
            raise ExternalCandidateImportError("Independent review requires editorial approval")
        if reviewer.casefold() == editor.reviewer.casefold():
            raise ExternalCandidateImportError("Independent reviewer must differ from the editor")
    recorded = ExternalCandidateAdaptationDecision(
        adaptation=adaptation,
        gate=gate,
        decision=decision,
        reviewer=reviewer,
        notes=notes,
        content_hash_snapshot=adaptation.payload_hash,
        idempotency_key=idempotency_key,
        request_fingerprint=fingerprint,
        decided_at=timezone.now(),
    )
    recorded.save_base(force_insert=True)
    if (
        gate == ExternalCandidateAdaptationDecision.Gate.INDEPENDENT
        and decision == ReviewStatus.APPROVED
        and editor is not None
    ):
        adaptation.candidate.status = ExternalQuestionCandidate.Status.READY_FOR_PROMOTION
        adaptation.candidate.save_base(update_fields=("status", "updated_at"))
    return recorded


def _assert_adaptation_approved(
    *,
    adaptation: ExternalCandidateAdaptation,
    candidate: ExternalQuestionCandidate,
    provenance: ExternalCandidateProvenance,
) -> None:
    latest = candidate.adaptations.order_by("-revision_number").first()
    if latest is None or latest.pk != adaptation.pk:
        raise ExternalCandidateImportError("Only the latest adaptation revision may be promoted")
    if adaptation.candidate_id != candidate.pk or adaptation.provenance_id != provenance.pk:
        raise ExternalCandidateImportError("Adaptation lineage does not match candidate/provenance")
    if adaptation.computed_payload_hash() != adaptation.payload_hash:
        raise ExternalCandidateImportError(
            "Adaptation payload hash no longer matches stored content"
        )
    if (
        adaptation.source_candidate_hash != candidate.content_hash
        or adaptation.source_record_hash != provenance.source_record_hash
    ):
        raise ExternalCandidateImportError("Adaptation source hash snapshots no longer match")
    if (
        adaptation.mapped_concept_id != candidate.mapped_concept_id
        or adaptation.mapped_weightage_entry_id != candidate.mapped_weightage_entry_id
    ):
        raise ExternalCandidateImportError(
            "Adaptation taxonomy/weightage snapshot no longer matches"
        )
    for gate in ExternalCandidateAdaptationDecision.Gate.values:
        review = adaptation.decisions.filter(gate=gate).first()
        if (
            review is None
            or review.decision != ReviewStatus.APPROVED
            or review.content_hash_snapshot != adaptation.payload_hash
        ):
            raise ExternalCandidateImportError("Both bound adaptation approvals are required")
    adaptation.full_clean(exclude=("payload_hash",))


@transaction.atomic
def promote_candidate_to_governed_draft(
    *,
    candidate: ExternalQuestionCandidate,
    provenance: ExternalCandidateProvenance,
    adaptation: ExternalCandidateAdaptation,
) -> Any:
    """Copy one fully reviewed derivative into a non-current governed DRAFT."""

    from question_bank.models import ItemVersion
    from question_bank.services.importer import _canonical_hash as bank_record_hash
    from question_bank.services.importer import import_records

    candidate = ExternalQuestionCandidate.objects.select_for_update().get(pk=candidate.pk)
    provenance = (
        ExternalCandidateProvenance.objects.select_for_update()
        .select_related("snapshot")
        .get(pk=provenance.pk)
    )
    adaptation = ExternalCandidateAdaptation.objects.select_for_update().get(pk=adaptation.pk)
    if provenance.candidate_id != candidate.pk:
        raise ExternalCandidateImportError("Selected provenance does not belong to the candidate")
    if candidate.status == ExternalQuestionCandidate.Status.PROMOTED:
        version = candidate.promoted_version
        if (
            version is not None
            and version.external_provenance_id == provenance.pk
            and version.external_adaptation_id == adaptation.pk
        ):
            return version
        raise ExternalCandidateImportError("Candidate was promoted with different lineage")
    snapshot = provenance.snapshot
    if snapshot.rights_status != ContentSource.RightsStatus.APPROVED:
        raise ExternalCandidateImportError("Dataset rights must be independently approved first")
    _assert_snapshot_complete_for_rights(snapshot)
    rights_decision = _assert_current_approved_rights_decision(snapshot)
    _assert_adaptation_rights_capabilities(
        rights_decision,
        transformation_method=adaptation.transformation_method,
    )
    if not rights_decision.permits_commercial_learner_delivery:
        raise ExternalCandidateImportError(
            "Current external rights do not explicitly permit commercial learner delivery"
        )
    if candidate.mapping_status != ExternalQuestionCandidate.MappingStatus.HUMAN_REVIEWED:
        raise ExternalCandidateImportError("Candidate taxonomy mapping needs human review")
    if candidate.status != ExternalQuestionCandidate.Status.READY_FOR_PROMOTION:
        raise ExternalCandidateImportError("Candidate is not marked ready for draft promotion")
    _assert_adaptation_approved(
        adaptation=adaptation,
        candidate=candidate,
        provenance=provenance,
    )
    source_year = provenance.source_year or "year not supplied"
    source_update = (
        snapshot.rights_source_updated_at.isoformat()
        if snapshot.rights_source_updated_at
        else "not supplied"
    )
    snapshot_citation = (
        f"{snapshot.rights_attribution}; {snapshot.dataset_id}@{snapshot.revision}; "
        f"{snapshot.config}/{snapshot.split}; source update {source_update}; "
        f"{snapshot.rights_change_disclosure}"
    )
    row_citation = (
        f"{snapshot.rights_attribution}; source year {source_year}; source row "
        f"{provenance.source_row_id}; translated/adapted using "
        f"{adaptation.transformation_method} {adaptation.transformation_version}; "
        f"independently adapted educational item; not an official examination release"
    )
    if provenance.source_url:
        row_citation += f"; canonical source {provenance.source_url}"
    external_id = f"EXT-{adaptation.payload_hash[:32].upper()}"
    source_external_id = (
        "EXTSRC-" + hashlib.sha256(str(snapshot.pk).encode()).hexdigest()[:32].upper()
    )
    record = {
        "external_id": external_id,
        "title": f"Reviewed adapted candidate {adaptation.payload_hash[:12]}",
        "development_only": False,
        "status": "DRAFT",
        "stem": adaptation.stem,
        "explanation": adaptation.explanation,
        "source": {
            "external_id": source_external_id,
            "title": f"{snapshot.rights_publisher}: {snapshot.dataset_id} reviewed snapshot",
            "source_type": "EDUCATIONAL",
            "provenance": snapshot.rights_provenance,
            "citation": snapshot_citation,
            "url": snapshot.source_file_locator,
            "publisher": snapshot.rights_publisher,
            "publication_year": (
                snapshot.rights_source_updated_at.year
                if snapshot.rights_source_updated_at
                else None
            ),
            "license_name": snapshot.rights_license_name,
            "license_url": snapshot.rights_license_url,
            "rights_holder": snapshot.rights_holder,
            "rights_notes": snapshot.rights_notes,
        },
        "source_citation": row_citation,
        "difficulty": "0.500",
        "estimated_seconds": 60,
        "rights_holder": snapshot.rights_holder,
        "license_name": snapshot.rights_license_name,
        "license_url": snapshot.rights_license_url,
        "rights_notes": (
            f"{snapshot.rights_notes}\nAttribution/change obligations: "
            f"{snapshot.rights_attribution}; {snapshot.rights_change_disclosure}"
        ),
        "options": [
            {
                "label": option["label"],
                "text": option["text"],
                "is_correct": option["label"] == adaptation.correct_label,
                "rationale": option["rationale"],
            }
            for option in adaptation.options
        ],
        "concepts": [
            {
                "code": adaptation.mapped_concept.code,
                "role": "PRIMARY",
                "weight": "1.000",
            }
        ],
    }
    imported = import_records([record], stop_on_error=True)
    if imported.failed or not (imported.created or imported.revised or imported.skipped):
        raise ExternalCandidateImportError("Governed draft import did not complete")
    digest = bank_record_hash(record)
    versions = ItemVersion.objects.filter(
        item__external_id=external_id,
        content_hash=digest,
    )
    if versions.count() != 1:
        raise ExternalCandidateImportError("Exact governed draft digest is missing or ambiguous")
    version = versions.get()
    if version.external_provenance_id not in {None, provenance.pk}:
        raise ExternalCandidateImportError("Governed draft has different external provenance")
    if version.external_adaptation_id not in {None, adaptation.pk}:
        raise ExternalCandidateImportError("Governed draft has a different adaptation")
    version.external_provenance = provenance
    version.external_adaptation = adaptation
    version.external_rights_decision = rights_decision
    version.external_rights_provenance_basis = rights_decision.provenance_basis
    version.external_rights_publisher = rights_decision.publisher
    version.external_rights_attribution = rights_decision.attribution
    version.external_rights_change_disclosure = rights_decision.change_disclosure
    version.external_rights_approved_scope = rights_decision.approved_scope
    version.external_rights_permits_internal_review_storage = (
        rights_decision.permits_internal_review_storage
    )
    version.external_rights_permits_derivative_creation = (
        rights_decision.permits_derivative_creation
    )
    version.external_rights_permits_translation = rights_decision.permits_translation
    version.external_rights_permits_commercial_learner_delivery = (
        rights_decision.permits_commercial_learner_delivery
    )
    version.external_rights_permits_external_processor = rights_decision.permits_external_processor
    version.external_rights_source_updated_at = rights_decision.source_updated_at
    version.external_rights_takedown_contact = rights_decision.takedown_contact
    version.external_rights_notes = rights_decision.notes
    version.external_rights_material_terms = _serialized_material_rights_terms(rights_decision)
    version.save(
        update_fields=(
            "external_provenance",
            "external_adaptation",
            "external_rights_decision",
            "external_rights_provenance_basis",
            "external_rights_publisher",
            "external_rights_attribution",
            "external_rights_change_disclosure",
            "external_rights_approved_scope",
            "external_rights_permits_internal_review_storage",
            "external_rights_permits_derivative_creation",
            "external_rights_permits_translation",
            "external_rights_permits_commercial_learner_delivery",
            "external_rights_permits_external_processor",
            "external_rights_source_updated_at",
            "external_rights_takedown_contact",
            "external_rights_notes",
            "external_rights_material_terms",
            "updated_at",
        )
    )
    candidate.promoted_version = version
    candidate.status = ExternalQuestionCandidate.Status.PROMOTED
    candidate.save_base(update_fields=("promoted_version", "status", "updated_at"))
    return version


def mark_mapping_human_reviewed(
    *,
    candidate: ExternalQuestionCandidate,
    concept: Concept,
    reviewer: str,
    notes: str,
) -> ExternalQuestionCandidate:
    reviewer = reviewer.strip()
    notes = notes.strip()
    if not reviewer or not notes:
        raise ExternalCandidateImportError("Reviewer and review notes are required")
    candidate.mapped_concept = concept
    candidate.mapped_topic = concept.topic
    candidate.mapped_domain = concept.topic.domain
    candidate.mapped_subject = concept.topic.subject
    candidate.mapped_weightage_entry = WeightageEntry.objects.filter(
        subject=concept.topic.subject,
        is_current=True,
        profile__is_current=True,
        profile__is_published=True,
        profile__blueprint__is_current=True,
        profile__blueprint__is_published=True,
        profile__blueprint__exam_cycle__is_current=True,
        profile__blueprint__exam_cycle__is_published=True,
        profile__blueprint__exam_cycle__exam_family__code="neet-pg",
        profile__blueprint__exam_cycle__exam_family__is_current=True,
    ).first()
    candidate.mapping_status = ExternalQuestionCandidate.MappingStatus.HUMAN_REVIEWED
    candidate.mapping_confidence = Decimal("1.000")
    candidate.mapping_method = "human-editorial-review"
    candidate.taxonomy_map_version = (
        candidate.taxonomy_map_version or "human-reviewed-current-taxonomy-v1"
    )
    candidate.mapping_reviewed_by = reviewer
    candidate.mapping_reviewed_at = timezone.now()
    candidate.mapping_review_notes = notes
    candidate.status = ExternalQuestionCandidate.Status.EDITORIAL_REVIEW
    candidate.full_clean()
    candidate.save_base(
        update_fields=(
            "mapped_concept",
            "mapped_topic",
            "mapped_domain",
            "mapped_subject",
            "mapped_weightage_entry",
            "mapping_status",
            "mapping_confidence",
            "mapping_method",
            "taxonomy_map_version",
            "mapping_reviewed_by",
            "mapping_reviewed_at",
            "mapping_review_notes",
            "status",
            "updated_at",
        )
    )
    return candidate


@transaction.atomic
def record_dataset_rights_review(
    *,
    snapshot: ExternalDatasetSnapshot,
    decision: str,
    reviewer: str,
    notes: str,
    idempotency_key: str,
    provenance_basis: str = "",
    rights_holder: str = "",
    license_name: str = "",
    license_url: str = "",
    publisher: str = "",
    attribution: str = "",
    change_disclosure: str = "",
    approved_scope: str = "",
    expires_at: Any = None,
    recheck_at: Any = None,
    source_updated_at: Any = None,
    takedown_contact: str = "",
    permits_internal_review_storage: bool = False,
    permits_derivative_creation: bool = False,
    permits_translation: bool = False,
    permits_commercial_learner_delivery: bool = False,
    permits_external_processor: bool = False,
) -> ExternalDatasetSnapshot:
    snapshot = ExternalDatasetSnapshot.objects.select_for_update().get(pk=snapshot.pk)
    reviewer = reviewer.strip()
    notes = notes.strip()
    idempotency_key = idempotency_key.strip()
    if decision not in {
        ContentSource.RightsStatus.APPROVED,
        ContentSource.RightsStatus.REJECTED,
    }:
        raise ExternalCandidateImportError("Rights review must be APPROVED or REJECTED")
    if not reviewer or not notes or not idempotency_key:
        raise ExternalCandidateImportError(
            "Reviewer, review notes, and an idempotency key are required"
        )
    capabilities = {
        "permits_internal_review_storage": permits_internal_review_storage,
        "permits_derivative_creation": permits_derivative_creation,
        "permits_translation": permits_translation,
        "permits_commercial_learner_delivery": permits_commercial_learner_delivery,
        "permits_external_processor": permits_external_processor,
    }
    if any(type(value) is not bool for value in capabilities.values()):
        raise ExternalCandidateImportError(
            "Rights capabilities must be supplied as explicit booleans"
        )
    if decision == ContentSource.RightsStatus.REJECTED and any(capabilities.values()):
        raise ExternalCandidateImportError("Rejected rights decisions cannot grant capabilities")
    payload = {
        "approved_scope": approved_scope.strip(),
        "attribution": attribution.strip(),
        "change_disclosure": change_disclosure.strip(),
        "decision": decision,
        "expires_at": expires_at.isoformat() if expires_at else "",
        "license_name": license_name.strip(),
        "license_url": license_url.strip(),
        "notes": notes,
        **capabilities,
        "provenance_basis": provenance_basis.strip(),
        "publisher": publisher.strip(),
        "recheck_at": recheck_at.isoformat() if recheck_at else "",
        "reviewer": reviewer,
        "rights_holder": rights_holder.strip(),
        "snapshot_id": str(snapshot.pk),
        "source_updated_at": source_updated_at.isoformat() if source_updated_at else "",
        "takedown_contact": takedown_contact.strip(),
    }
    request_fingerprint = hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    existing = ExternalDatasetRightsDecision.objects.filter(idempotency_key=idempotency_key).first()
    if existing:
        if existing.request_fingerprint != request_fingerprint:
            raise ExternalCandidateImportError(
                "Rights idempotency key was already used for a different decision"
            )
        return snapshot
    if decision == ContentSource.RightsStatus.APPROVED:
        _assert_snapshot_complete_for_rights(snapshot)
        allowed_basis = {
            ContentSource.Provenance.LICENSED,
            ContentSource.Provenance.OPEN_LICENSE,
            ContentSource.Provenance.PUBLIC_DOMAIN,
        }
        if provenance_basis not in allowed_basis:
            raise ExternalCandidateImportError("Approved external rights need a serving-safe basis")
        required = {
            "rights_holder": rights_holder,
            "license_name": license_name,
            "license_url": license_url,
            "publisher": publisher,
            "attribution": attribution,
            "change_disclosure": change_disclosure,
            "approved_scope": approved_scope,
            "takedown_contact": takedown_contact,
        }
        missing = [name for name, value in required.items() if not value.strip()]
        if missing:
            raise ExternalCandidateImportError(
                "Approved rights metadata is incomplete: " + ", ".join(missing)
            )
        placeholder = re.compile(r"\b(pending|unknown|unverified|tbd|to be determined)\b", re.I)
        if any(placeholder.search(value) for value in required.values()):
            raise ExternalCandidateImportError("Approved rights metadata contains placeholders")
        if not license_url.startswith("https://"):
            raise ExternalCandidateImportError("Approved license/terms URL must use HTTPS")
    normalized_material_terms = {
        "approved_scope": approved_scope.strip(),
        "attribution": attribution.strip(),
        "change_disclosure": change_disclosure.strip(),
        "license_name": license_name.strip(),
        "license_url": license_url.strip(),
        "notes": notes,
        **capabilities,
        "provenance_basis": provenance_basis.strip(),
        "publisher": publisher.strip(),
        "rights_holder": rights_holder.strip(),
        "source_updated_at": source_updated_at,
        "takedown_contact": takedown_contact.strip(),
    }
    previous_decision = snapshot.rights_decisions.order_by(
        "-decided_at", "-created_at", "-pk"
    ).first()
    material_terms_changed = bool(
        decision == ContentSource.RightsStatus.APPROVED
        and previous_decision is not None
        and previous_decision.decision == ContentSource.RightsStatus.APPROVED
        and _material_rights_terms(previous_decision)
        != _material_rights_terms(normalized_material_terms)
    )
    now = timezone.now()
    rights_decision = ExternalDatasetRightsDecision(
        snapshot=snapshot,
        decision=decision,
        provenance_basis=provenance_basis.strip(),
        rights_holder=rights_holder.strip(),
        license_name=license_name.strip(),
        license_url=license_url.strip(),
        publisher=publisher.strip(),
        attribution=attribution.strip(),
        change_disclosure=change_disclosure.strip(),
        approved_scope=approved_scope.strip(),
        permits_internal_review_storage=permits_internal_review_storage,
        permits_derivative_creation=permits_derivative_creation,
        permits_translation=permits_translation,
        permits_commercial_learner_delivery=permits_commercial_learner_delivery,
        permits_external_processor=permits_external_processor,
        expires_at=expires_at,
        recheck_at=recheck_at,
        source_updated_at=source_updated_at,
        takedown_contact=takedown_contact.strip(),
        reviewer=reviewer,
        notes=notes,
        idempotency_key=idempotency_key,
        request_fingerprint=request_fingerprint,
        decided_at=now,
    )
    rights_decision.save_base(force_insert=True)
    snapshot.rights_status = decision
    snapshot.rights_verified_by = reviewer
    snapshot.rights_verified_at = now
    snapshot.rights_notes = notes
    if decision == ContentSource.RightsStatus.APPROVED:
        snapshot.rights_provenance = provenance_basis.strip()
        snapshot.rights_holder = rights_holder.strip()
        snapshot.rights_license_name = license_name.strip()
        snapshot.rights_license_url = license_url.strip()
        snapshot.rights_publisher = publisher.strip()
        snapshot.rights_attribution = attribution.strip()
        snapshot.rights_change_disclosure = change_disclosure.strip()
        snapshot.rights_source_updated_at = source_updated_at
    snapshot.full_clean()
    rights_update_fields: tuple[str, ...] = (
        "rights_status",
        "rights_verified_by",
        "rights_verified_at",
        "rights_notes",
        "updated_at",
    )
    if decision == ContentSource.RightsStatus.APPROVED:
        rights_update_fields = (
            *rights_update_fields[:-1],
            "rights_provenance",
            "rights_holder",
            "rights_license_name",
            "rights_license_url",
            "rights_publisher",
            "rights_attribution",
            "rights_change_disclosure",
            "rights_source_updated_at",
            "updated_at",
        )
    snapshot.save_base(update_fields=rights_update_fields)
    if decision != ContentSource.RightsStatus.APPROVED or material_terms_changed:
        from question_bank.models import ItemVersion

        ItemVersion.objects.filter(
            external_provenance__snapshot=snapshot,
        ).update(
            status=ItemVersion.Status.QUARANTINED,
            is_current=False,
            updated_at=now,
        )
    return snapshot


def remap_external_candidates(
    *, batch_size: int = 500, dry_run: bool = False
) -> dict[str, int | bool]:
    """Re-run deterministic taxonomy mapping without changing candidate content or status."""

    if not 1 <= batch_size <= 5000:
        raise ExternalCandidateImportError("batch_size must be from 1 to 5000")
    counts: dict[str, int | bool] = {
        "dry_run": dry_run,
        "processed": 0,
        "updated": 0,
        "skipped_human_reviewed": 0,
        "unmapped": 0,
        "partial": 0,
        "auto_mapped": 0,
        "needs_review": 0,
    }

    def process() -> None:
        resolver = TaxonomyResolver()
        counts["skipped_human_reviewed"] = ExternalQuestionCandidate.objects.filter(
            mapping_status__in=(
                ExternalQuestionCandidate.MappingStatus.HUMAN_REVIEWED,
                ExternalQuestionCandidate.MappingStatus.REJECTED,
            )
        ).count()
        queryset = ExternalQuestionCandidate.objects.exclude(
            mapping_status__in=(
                ExternalQuestionCandidate.MappingStatus.HUMAN_REVIEWED,
                ExternalQuestionCandidate.MappingStatus.REJECTED,
            )
        ).prefetch_related("provenances")
        for candidate in queryset.iterator(chunk_size=batch_size):
            counts["processed"] = int(counts["processed"]) + 1
            provenances = list(candidate.provenances.all())
            if not provenances:
                continue
            values: list[ResolvedMapping] = []
            for provenance in provenances:
                values.append(
                    resolver.resolve(
                        NormalizedCandidate(
                            source_row_id=provenance.source_row_id,
                            source_row_index=provenance.source_row_index,
                            source_record_hash=provenance.source_record_hash,
                            stem=candidate.stem,
                            options=candidate.options,
                            correct_labels=candidate.correct_labels,
                            explanation=candidate.explanation,
                            question_kind=candidate.question_kind,
                            language=candidate.language,
                            content_role=candidate.content_role,
                            content_hash=candidate.content_hash,
                            source_url=provenance.source_url,
                            source_subject=provenance.source_subject,
                            source_domain=provenance.source_domain,
                            source_topic=provenance.source_topic,
                            source_concept=provenance.source_concept,
                            source_year=provenance.source_year,
                            source_metadata=provenance.source_metadata,
                            answer_caveat=provenance.answer_caveat,
                        )
                    )
                )
            mapping = _consolidate_mappings(values)
            status_counters: dict[str, str] = {
                ExternalQuestionCandidate.MappingStatus.UNMAPPED: "unmapped",
                ExternalQuestionCandidate.MappingStatus.PARTIAL: "partial",
                ExternalQuestionCandidate.MappingStatus.AUTO_MAPPED: "auto_mapped",
                ExternalQuestionCandidate.MappingStatus.NEEDS_REVIEW: "needs_review",
            }
            status_counter = status_counters.get(mapping.status, "needs_review")
            counts[status_counter] = int(counts[status_counter]) + 1
            desired = (
                *_mapping_signature(mapping),
                mapping.status,
                mapping.confidence,
                mapping.method,
                mapping.taxonomy_map_version,
            )
            current = (
                *_candidate_mapping_signature(candidate),
                candidate.mapping_status,
                candidate.mapping_confidence,
                candidate.mapping_method,
                candidate.taxonomy_map_version,
            )
            if current == desired:
                continue
            candidate.mapped_subject = mapping.subject
            candidate.mapped_domain = mapping.domain
            candidate.mapped_topic = mapping.topic
            candidate.mapped_concept = mapping.concept
            candidate.mapped_weightage_entry = mapping.weightage_entry
            candidate.mapping_status = mapping.status
            candidate.mapping_confidence = mapping.confidence
            candidate.mapping_method = mapping.method
            candidate.taxonomy_map_version = mapping.taxonomy_map_version
            candidate.save_base(
                update_fields=(
                    "mapped_subject",
                    "mapped_domain",
                    "mapped_topic",
                    "mapped_concept",
                    "mapped_weightage_entry",
                    "mapping_status",
                    "mapping_confidence",
                    "mapping_method",
                    "taxonomy_map_version",
                    "updated_at",
                )
            )
            counts["updated"] = int(counts["updated"]) + 1

    with transaction.atomic():
        process()
        if dry_run:
            transaction.set_rollback(True)
    return counts


def blocked_dataset_manifest() -> dict[str, Any]:
    """Metadata only: MedMCQA question text is intentionally not fetched or staged."""

    return {
        "dataset_id": "openlifescienceai/medmcqa",
        "status": "BLOCKED_NO_TEXT_INGESTION",
        "reason": (
            "Dataset-card licensing does not resolve the rights/provenance of underlying "
            "exam, textbook, and open-web content; NEET-PG non-disclosure obligations make "
            "purported recalled questions unsuitable for this bank."
        ),
        "question_text_stored": False,
    }


def blocked_dataset_manifests() -> tuple[dict[str, Any], ...]:
    """Return the complete metadata-only blocked-source register.

    These records are deliberately hand-authored policy metadata. They must never be
    populated from downloaded question text or treated as ingestion manifests.
    """

    return (
        blocked_dataset_manifest(),
        {
            "dataset_id": "jind11/MedQA",
            "status": "BLOCKED_NO_TEXT_INGESTION",
            "reason": (
                "The repository licence covers code but does not establish a complete "
                "redistribution chain for the separately distributed medical-exam and "
                "textbook content."
            ),
            "question_text_stored": False,
        },
        {
            "dataset_id": "actual-or-recalled-neet-pg-content",
            "status": "BLOCKED_NO_TEXT_INGESTION",
            "reason": (
                "NBEMS confidentiality and non-disclosure rules prohibit building this "
                "bank from actual, recalled, solicited, or purported NEET-PG questions."
            ),
            "question_text_stored": False,
        },
        _collegedunia_blocked_manifest(),
        _prepp_neetpg_2025_blocked_manifest(),
    )


def _collegedunia_blocked_manifest() -> dict[str, Any]:
    """Return policy metadata only; no linked page or PDF content is retained."""

    return {
        "dataset_id": COLLEGEDUNIA_BLOCKED_DATASET_ID,
        "status": "BLOCKED_NO_TEXT_INGESTION",
        "reason": (
            "Third-party NEET-PG question-paper and recalled-paper links are not an "
            "official NBEMS release or a reuse grant and may not enter this bank."
        ),
        "landing_url": COLLEGEDUNIA_QUESTION_PAPER_LANDING_URL,
        "usage_policy_url": COLLEGEDUNIA_USAGE_POLICY_URL,
        "audit_date": COLLEGEDUNIA_QUESTION_PAPER_AUDIT_DATE,
        "reviewed_pdf_urls": COLLEGEDUNIA_REVIEWED_PDF_URLS,
        "question_text_stored": False,
        "answer_keys_stored": False,
        "network_fetch_permitted": False,
    }


def _prepp_neetpg_2025_blocked_manifest() -> dict[str, Any]:
    """Return the non-content receipt for the user-supplied memory-based PDF pair."""

    return {
        "dataset_id": PREPP_NEETPG_2025_BLOCKED_DATASET_ID,
        "status": "BLOCKED_NO_TEXT_INGESTION",
        "reason": (
            "The supplied NEET-PG 2025 question-paper and answer-key pair is classified as "
            "memory-based recalled content, not an authenticated NBEMS release or reuse grant."
        ),
        "source_label": "Prepp NEET-PG 2025 memory-based question-paper/answer-key pair",
        "source_classification": "MEMORY_BASED_RECALLED_NEET_PG_CONTENT",
        "audit_date": PREPP_NEETPG_2025_AUDIT_DATE,
        "declared_question_count": PREPP_NEETPG_2025_DECLARED_QUESTION_COUNT,
        "artifacts": PREPP_NEETPG_2025_ARTIFACTS,
        "question_text_stored": False,
        "answer_keys_stored": False,
        "images_stored": False,
        "network_fetch_permitted": False,
        "learner_serving_permitted": False,
    }


def collegedunia_blocked_question_origin(reference: str) -> dict[str, Any] | None:
    """Match a blocked Collegedunia question origin without retrieving its content."""

    value = str(reference or "").strip()
    if value == COLLEGEDUNIA_BLOCKED_DATASET_ID:
        return _collegedunia_blocked_manifest()
    parsed = urlparse(value)
    if parsed.scheme.casefold() not in {"http", "https"}:
        return None
    host = (parsed.hostname or "").rstrip(".").casefold()
    path = unquote(parsed.path).casefold()
    normalized_path = re.sub(r"[^a-z0-9]+", "-", path).strip("-")
    if host == "questions.collegedunia.com":
        return _collegedunia_blocked_manifest()
    if host in {"collegedunia.com", "www.collegedunia.com"} and (
        "neet-pg" in normalized_path and "question-paper" in normalized_path
    ):
        return _collegedunia_blocked_manifest()
    reviewed_pdf_paths = {
        unquote(urlparse(url).path).casefold() for url in COLLEGEDUNIA_REVIEWED_PDF_URLS
    }
    if host in {
        "image-static.collegedunia.com",
        "images.collegedunia.com",
        "assets.collegedunia.com",
    } and (
        path in reviewed_pdf_paths
        or (
            path.endswith(".pdf")
            and "neet-pg" in normalized_path
            and ("question" in normalized_path or "pyq" in normalized_path)
        )
    ):
        return _collegedunia_blocked_manifest()
    return None
