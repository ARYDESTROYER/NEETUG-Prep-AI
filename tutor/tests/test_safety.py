from common.privacy import redact_personal_identifiers, screen_personal_identifiers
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


def test_student_and_hospital_identifiers_are_redacted_locally():
    raw = (
        "My name is Rahul Sharma and my address is Flat 7, 12 MG Road, Bengaluru 560001. "
        "Student ID: NEET-24-A19, registration number REG/2026/17, roll number 883201, "
        "MRN: HSP-7788, UHID 9912-AB. Explain beta blockers."
    )

    screened = screen_personal_identifiers(raw)

    assert screened.provider_safe is True
    assert screened.identifiers_found is True
    for raw_value in (
        "Rahul Sharma",
        "Flat 7, 12 MG Road",
        "560001",
        "NEET-24-A19",
        "REG/2026/17",
        "883201",
        "HSP-7788",
        "9912-AB",
    ):
        assert raw_value not in screened.text
    assert "[REDACTED_NAME]" in screened.text
    assert "[REDACTED_ADDRESS]" in screened.text
    assert screened.text.count("[REDACTED_ID]") == 5

    standalone_address = screen_personal_identifiers(
        "Send the notes to Flat 7, 12 MG Road, Bengaluru 560001."
    )
    assert standalone_address.provider_safe is True
    assert "Flat 7" not in standalone_address.text
    assert "560001" not in standalone_address.text


def test_ambiguous_name_like_text_fails_closed_for_provider_use():
    ambiguous = screen_personal_identifiers("Rahul Sharma here. Explain beta blockers.")
    general = screen_personal_identifiers("Explain the mechanism of beta blockers for NEET-PG.")

    assert ambiguous.identifiers_found is True
    assert ambiguous.provider_safe is False
    assert general.identifiers_found is False
    assert general.provider_safe is True
