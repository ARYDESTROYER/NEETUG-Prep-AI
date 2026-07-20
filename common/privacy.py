from __future__ import annotations

import re
from dataclasses import dataclass

EMAIL_PATTERN = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)
PHONE_PATTERN = re.compile(r"(?<!\w)(?:\+?\d[\d\s().-]{8,}\d)(?!\w)")

_NAME_WORD = r"[A-Za-z][A-Za-z.'\-]{0,39}"
_TITLE_NAME_WORD = r"[A-Z][A-Za-z.'\-]{1,39}"
MY_NAME_PATTERN = re.compile(
    rf"\b(?P<prefix>(?:my\s+name\s+is|(?:full\s+)?name\s*[:=])\s*)"
    rf"(?P<value>{_NAME_WORD}(?:\s+{_NAME_WORD}){{0,3}}?)"
    r"(?=\s*(?:[,.;!?]|$|\band\b|\bfrom\b|\bliving\b|\bresiding\b))",
    re.IGNORECASE,
)
SELF_INTRO_NAME_PATTERN = re.compile(
    rf"\b(?P<prefix>(?i:i\s+am|i['\u2019]m|this\s+is)\s+)"
    rf"(?P<value>{_TITLE_NAME_WORD}(?:\s+{_TITLE_NAME_WORD}){{1,3}}?)"
    r"(?=\s*(?:[,.;!?]|$|\band\b|\bfrom\b|\bliving\b|\bresiding\b))"
)
PATIENT_NAME_PATTERN = re.compile(
    rf"\b(?P<prefix>(?:patient|student)\s+)(?P<value>{_NAME_WORD}(?:\s+{_NAME_WORD}){{1,3}}?)"
    r"(?=\s*(?:[,.;!?]|$|\bwith\b|\bfrom\b|\bhas\b|\basked\b|\bcan\b|\bcould\b|\bmay\b|\bwas\b|\bis\b))",
    re.IGNORECASE,
)

LABELED_ADDRESS_PATTERN = re.compile(
    r"\b(?P<prefix>(?:(?:my\s+)?address\s*(?:(?:is)\s+|[:=]\s*)|"
    r"i\s+(?:live|reside)\s+at\s+|residing\s+at\s+))"
    r"(?P<value>[^\n.;!?]{3,160})",
    re.IGNORECASE,
)
STREET_ADDRESS_PATTERN = re.compile(
    r"\b(?:(?:flat|house|plot|door|room)\s*(?:no\.?\s*)?[A-Za-z0-9/\-]+\s*,?\s*)?"
    r"\d{1,6}(?:[/\-][A-Za-z0-9]+)?\s+"
    r"(?:[A-Za-z0-9.'\-]+\s+){0,6}"
    r"(?:road|rd|street|st|lane|ln|avenue|ave|boulevard|blvd|"
    r"colony|nagar|marg|cross|layout|sector)\b"
    r"(?:\s*,\s*[A-Za-z][A-Za-z .'\-]{1,30})?"
    r"(?:\s*[-,]?\s*\d{5,6})?",
    re.IGNORECASE,
)
POSTAL_CODE_PATTERN = re.compile(
    r"\b(?P<prefix>(?:pin(?:code)?|postal\s+code|zip\s+code)\s*(?:(?:is)\s+|[:#=\-]\s*|\s+))"
    r"(?P<value>[A-Z0-9][A-Z0-9 -]{3,11})\b",
    re.IGNORECASE,
)

_IDENTIFIER_LABEL = (
    r"(?:student\s+(?:id|number|no\.?)|candidate\s+(?:id|number|no\.?)|"
    r"registration\s+(?:id|number|no\.?)|roll\s+(?:id|number|no\.?)|"
    r"enrol(?:l)?ment\s+(?:id|number|no\.?)|neet(?:[- ]?pg)?\s+(?:id|roll\s+no\.?)|"
    r"mrn|uhid|hospital\s+(?:id|number|no\.?)|patient\s+(?:id|number|no\.?)|"
    r"medical\s+record\s+(?:id|number|no\.?)|aadhaar\s+(?:id|number|no\.?)|"
    r"passport\s+(?:id|number|no\.?))"
)
LABELED_IDENTIFIER_PATTERN = re.compile(
    rf"\b(?P<prefix>{_IDENTIFIER_LABEL}\s*(?:(?:is)\s+|[:#=\-]\s*|\s+))"
    r"(?P<value>[A-Z0-9][A-Z0-9./_\-]{2,63})\b",
    re.IGNORECASE,
)

POTENTIAL_FULL_NAME_PATTERN = re.compile(rf"\b{_TITLE_NAME_WORD}(?:\s+{_TITLE_NAME_WORD}){{1,3}}\b")
UNRESOLVED_IDENTIFIER_CONTEXT_PATTERN = re.compile(
    rf"\b(?:my\s+name\s+is|(?:full\s+)?name\s*[:=]|{_IDENTIFIER_LABEL}|"
    r"(?:my\s+)?address\s*(?:is|[:=])|i\s+(?:live|reside)\s+at)\b"
    r"(?![^\n.;!?]{0,80}\[REDACTED_)",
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


@dataclass(frozen=True)
class PrivacyScreeningResult:
    text: str
    identifiers_found: bool
    provider_safe: bool


def is_personal_medical_request(text: str) -> bool:
    return any(pattern.search(text) for pattern in PERSONAL_MEDICAL_PATTERNS)


def _replace_value(pattern: re.Pattern[str], marker: str, text: str) -> str:
    return pattern.sub(lambda match: f"{match.group('prefix')}{marker}", text)


def _has_potential_full_name(text: str) -> bool:
    for match in POTENTIAL_FULL_NAME_PATTERN.finditer(text):
        tokens = match.group(0).split()
        if any(len(token) > 1 and token.isupper() for token in tokens):
            continue
        return True
    return False


def screen_personal_identifiers(text: str) -> PrivacyScreeningResult:
    """Redact deterministic identifiers and fail closed on ambiguous name-like text."""

    original = str(text)
    redacted = EMAIL_PATTERN.sub("[REDACTED_EMAIL]", original)
    redacted = PHONE_PATTERN.sub("[REDACTED_PHONE]", redacted)
    redacted = _replace_value(MY_NAME_PATTERN, "[REDACTED_NAME]", redacted)
    redacted = _replace_value(SELF_INTRO_NAME_PATTERN, "[REDACTED_NAME]", redacted)
    redacted = _replace_value(PATIENT_NAME_PATTERN, "[REDACTED_NAME]", redacted)
    redacted = _replace_value(LABELED_ADDRESS_PATTERN, "[REDACTED_ADDRESS]", redacted)
    redacted = STREET_ADDRESS_PATTERN.sub("[REDACTED_ADDRESS]", redacted)
    redacted = _replace_value(POSTAL_CODE_PATTERN, "[REDACTED_POSTAL_CODE]", redacted)
    redacted = _replace_value(LABELED_IDENTIFIER_PATTERN, "[REDACTED_ID]", redacted)

    residual = redacted
    provider_safe = not any(
        pattern.search(residual)
        for pattern in (
            EMAIL_PATTERN,
            PHONE_PATTERN,
            STREET_ADDRESS_PATTERN,
            UNRESOLVED_IDENTIFIER_CONTEXT_PATTERN,
        )
    ) and not _has_potential_full_name(residual)
    return PrivacyScreeningResult(
        text=redacted,
        identifiers_found=redacted != original or not provider_safe,
        provider_safe=provider_safe,
    )


def redact_personal_identifiers(text: str) -> str:
    """Remove common direct identifiers before persistence or provider calls."""

    return screen_personal_identifiers(text).text
