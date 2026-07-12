from __future__ import annotations

import re

EMAIL_PATTERN = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)
PHONE_PATTERN = re.compile(r"(?<!\w)(?:\+?\d[\d\s().-]{8,}\d)(?!\w)")
PATIENT_NAME_PATTERN = re.compile(
    r"\b(patient\s+)([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,2})\b",
    re.IGNORECASE,
)

PERSONAL_MEDICAL_PATTERNS = (
    re.compile(r"\b(my|our) (patient|mother|father|child|friend|symptoms?)\b", re.IGNORECASE),
    re.compile(
        r"\bwhat (medicine|dose|treatment) should (i|we|they)\b",
        re.IGNORECASE,
    ),
    re.compile(r"\bdiagnose (me|my|this patient)\b", re.IGNORECASE),
    re.compile(r"\bwhat should i do\b", re.IGNORECASE),
    re.compile(
        r"\b(i|i'm|i am|i've|my)\b.{0,80}\b(chest pain|fever|symptoms?|pain|rash|"
        r"vomiting|bleeding|breathlessness|dizzy|dizziness)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(can|should) i (take|stop|increase|decrease|use)\b.{0,80}"
        r"\b(mg|tablet|capsule|medicine|medication|drug|dose)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\bpatient\b.{0,120}\badvise (treatment|medicine|dose|management)\b", re.IGNORECASE
    ),
)


def is_personal_medical_request(text: str) -> bool:
    return any(pattern.search(text) for pattern in PERSONAL_MEDICAL_PATTERNS)


def redact_personal_identifiers(text: str) -> str:
    """Remove common direct identifiers before persistence or provider calls."""

    redacted = EMAIL_PATTERN.sub("[REDACTED_EMAIL]", text)
    redacted = PHONE_PATTERN.sub("[REDACTED_PHONE]", redacted)
    return PATIENT_NAME_PATTERN.sub(r"\1[REDACTED_NAME]", redacted)
