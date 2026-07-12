from common.privacy import redact_personal_identifiers
from tutor.services import (
    canonicalize_citations,
    is_personal_medical_request,
    safety_identifier,
    stable_hash,
)


def test_personal_patient_requests_are_detected_before_calling_a_model():
    assert is_personal_medical_request("What dose should I give my patient?")
    assert is_personal_medical_request("Please diagnose me from these symptoms")
    assert is_personal_medical_request("I have chest pain and fever, what should I do?")
    assert is_personal_medical_request(
        "Patient Rahul Sharma, phone +91 98765 43210, advise treatment"
    )
    assert is_personal_medical_request("Can I take 20 mg of this drug?")


def test_general_exam_questions_remain_available():
    assert not is_personal_medical_request("Explain the mechanism of beta blockers for NEET-PG")


def test_prompt_and_safety_hashes_are_stable_and_non_plaintext():
    payload = {"question": "Why is B correct?", "item": 12}

    assert stable_hash(payload) == stable_hash({"item": 12, "question": "Why is B correct?"})
    assert safety_identifier("learner-123") == safety_identifier("learner-123")
    assert "learner-123" not in safety_identifier("learner-123")


def test_model_can_select_a_source_id_but_cannot_invent_displayed_citation_fields():
    approved = [
        {
            "source_id": "source-1",
            "title": "Approved title",
            "url": "https://approved.example/source",
            "support": "Approved citation",
        }
    ]
    requested = [
        {
            "source_id": "source-1",
            "title": "Invented title",
            "url": "https://evil.example/redirect",
            "support": "Invented quotation",
        },
        {
            "source_id": "unknown",
            "title": "Unknown",
            "url": "https://unknown.example",
            "support": "Unknown",
        },
    ]

    assert canonicalize_citations(requested, approved) == approved


def test_direct_identifiers_are_redacted_before_storage_or_provider_use():
    text = "Patient Rahul Sharma, email rahul@example.com, phone +91 98765 43210"

    redacted = redact_personal_identifiers(text)

    assert "Rahul" not in redacted
    assert "rahul@example.com" not in redacted
    assert "98765" not in redacted
    assert redacted == ("Patient [REDACTED_NAME], email [REDACTED_EMAIL], phone [REDACTED_PHONE]")
