from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError as DjangoValidationError
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from accounts.models import Learner, LearnerIdentityTransition, LearnerSession
from accounts.services import purge_expired_guest_learners
from tutor.models import TutorRun, TutorRunMode

pytestmark = pytest.mark.django_db

PASSWORD = "correct horse battery staple 87!"


def create_anonymous(client: APIClient, **overrides):
    payload = {"daily_minutes": 75, "target_score": 600, **overrides}
    response = client.post(reverse("accounts:anonymous"), payload, format="json")
    assert response.status_code == status.HTTP_201_CREATED
    return response


def test_anonymous_token_is_hashed_and_authenticates_with_bearer_and_guest_header():
    client = APIClient()
    response = create_anonymous(client, onboarding_metadata={"source": "pathfinder"})
    raw_token = response.data["token"]
    learner_id = response.data["learner"]["id"]

    session = LearnerSession.objects.get(learner_id=learner_id)
    assert raw_token not in session.token_hash
    assert session.token_hash == LearnerSession.objects.hash_token(raw_token)
    assert len(session.token_hash) == 64

    client.credentials(HTTP_AUTHORIZATION=f"Bearer {raw_token}")
    me = client.get(reverse("accounts:me"))
    assert me.status_code == status.HTTP_200_OK
    assert str(me.data["id"]) == str(learner_id)
    session.refresh_from_db()
    assert session.last_used_at is not None

    guest_client = APIClient()
    guest_client.credentials(HTTP_X_GUEST_TOKEN=raw_token)
    assert guest_client.get(reverse("accounts:me")).status_code == status.HTTP_200_OK


def test_expired_and_unknown_tokens_are_rejected():
    client = APIClient()
    response = create_anonymous(client)
    session = LearnerSession.objects.get(learner_id=response.data["learner_id"])
    session.expires_at = timezone.now() - timedelta(seconds=1)
    session.save(update_fields=("expires_at", "updated_at"))

    client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['token']}")
    assert client.get(reverse("accounts:me")).status_code == status.HTTP_401_UNAUTHORIZED

    client.credentials(HTTP_AUTHORIZATION="Bearer not-a-real-token")
    assert client.get(reverse("accounts:me")).status_code == status.HTTP_401_UNAUTHORIZED


def test_claim_preserves_learner_uuid_and_rotates_token():
    client = APIClient()
    guest = create_anonymous(client)
    original_id = guest.data["learner"]["id"]
    old_token = guest.data["token"]
    second_guest_session, _second_guest_token = LearnerSession.objects.issue(
        learner=Learner.objects.get(pk=original_id),
        kind=LearnerSession.Kind.ANONYMOUS,
    )
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {old_token}")

    claimed = client.post(
        reverse("accounts:claim"),
        {"email": "Student@Example.com", "password": PASSWORD},
        format="json",
    )
    assert claimed.status_code == status.HTTP_200_OK
    assert str(claimed.data["learner"]["id"]) == str(original_id)
    assert claimed.data["token"] != old_token
    assert Learner.objects.get(pk=original_id).user.email == "student@example.com"
    assert LearnerSession.objects.get(
        token_hash=LearnerSession.objects.hash_token(old_token)
    ).revoked_at
    second_guest_session.refresh_from_db()
    assert second_guest_session.revoked_at is not None
    transition = LearnerIdentityTransition.objects.get()
    assert transition.kind == LearnerIdentityTransition.Kind.CLAIM_NEW_ACCOUNT
    assert str(transition.canonical_learner_id_snapshot) == str(original_id)
    assert transition.retired_learner_id_snapshot is None
    assert (
        transition.request_session_id_snapshot
        == LearnerSession.objects.get(token_hash=LearnerSession.objects.hash_token(old_token)).pk
    )

    assert client.get(reverse("accounts:me")).status_code == status.HTTP_401_UNAUTHORIZED
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {claimed.data['token']}")
    me = client.get(reverse("accounts:me"))
    assert me.status_code == status.HTTP_200_OK
    assert str(me.data["id"]) == str(original_id)
    assert me.data["is_registered"] is True


def test_identity_transition_audit_is_append_only_through_base_manager_paths():
    client = APIClient()
    guest = create_anonymous(client)
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {guest.data['token']}")
    claimed = client.post(
        reverse("accounts:claim"),
        {"email": "append-only@example.com", "password": PASSWORD},
        format="json",
    )
    assert claimed.status_code == status.HTTP_200_OK
    transition = LearnerIdentityTransition.objects.get()

    with pytest.raises(DjangoValidationError, match="append-only"):
        LearnerIdentityTransition._base_manager.filter(pk=transition.pk).update(
            kind=LearnerIdentityTransition.Kind.REGISTER_NEW_ACCOUNT
        )
    with pytest.raises(DjangoValidationError, match="append-only"):
        LearnerIdentityTransition._base_manager.filter(pk=transition.pk).delete()
    transition.refresh_from_db()
    assert transition.kind == LearnerIdentityTransition.Kind.CLAIM_NEW_ACCOUNT


def test_register_with_guest_token_keeps_guest_history_and_preferences_in_place():
    client = APIClient()
    guest = create_anonymous(
        client,
        daily_minutes=85,
        target_score=645,
        onboarding_metadata={"pathfinder": "complete"},
    )
    original_id = guest.data["learner_id"]
    old_token = guest.data["token"]
    source_run = TutorRun.objects.create(
        learner_id=original_id,
        mode=TutorRunMode.LESSON,
        input_hash="a" * 64,
    )
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {old_token}")

    registered = client.post(
        reverse("accounts:register"),
        {"email": "guest-register@example.com", "password": PASSWORD},
        format="json",
    )

    assert registered.status_code == status.HTTP_201_CREATED
    assert str(registered.data["learner_id"]) == str(original_id)
    learner = Learner.objects.get(pk=original_id)
    assert learner.user.email == "guest-register@example.com"
    assert learner.daily_minutes == 85
    assert learner.target_score == 645
    assert learner.onboarding_metadata == {"pathfinder": "complete"}
    source_run.refresh_from_db()
    assert source_run.learner_id == learner.pk
    assert LearnerSession.objects.get(
        token_hash=LearnerSession.objects.hash_token(old_token)
    ).revoked_at
    transition = LearnerIdentityTransition.objects.get()
    assert transition.kind == LearnerIdentityTransition.Kind.REGISTER_NEW_ACCOUNT
    assert str(transition.canonical_learner_id_snapshot) == str(original_id)
    assert transition.retired_learner_id_snapshot is None

    assert client.get(reverse("accounts:me")).status_code == status.HTTP_401_UNAUTHORIZED
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {registered.data['token']}")
    assert client.get(reverse("accounts:me")).status_code == status.HTTP_200_OK


def test_duplicate_email_is_rejected_case_insensitively_for_register_and_claim():
    client = APIClient()
    first = client.post(
        reverse("accounts:register"),
        {"email": "student@example.com", "password": PASSWORD},
        format="json",
    )
    assert first.status_code == status.HTTP_201_CREATED

    duplicate = client.post(
        reverse("accounts:register"),
        {"email": "STUDENT@example.com", "password": PASSWORD},
        format="json",
    )
    assert duplicate.status_code == status.HTTP_400_BAD_REQUEST

    guest = create_anonymous(client)
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {guest.data['token']}")
    duplicate_claim = client.post(
        reverse("accounts:claim"),
        {"email": "Student@example.com", "password": PASSWORD},
        format="json",
    )
    assert duplicate_claim.status_code == status.HTTP_400_BAD_REQUEST
    assert Learner.objects.get(pk=guest.data["learner_id"]).user_id is None


def test_logout_revokes_current_token():
    client = APIClient()
    registered = client.post(
        reverse("accounts:register"),
        {"email": "logout@example.com", "password": PASSWORD},
        format="json",
    )
    token = registered.data["token"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    assert client.post(reverse("accounts:logout")).status_code == status.HTTP_204_NO_CONTENT
    assert client.get(reverse("accounts:me")).status_code == status.HTTP_401_UNAUTHORIZED
    assert (
        LearnerSession.objects.get(token_hash=LearnerSession.objects.hash_token(token)).revoked_at
        is not None
    )


def test_login_issues_a_fresh_account_token_without_storing_it():
    user = get_user_model().objects.create_user(
        username="login@example.com",
        email="login@example.com",
        password=PASSWORD,
    )
    learner = Learner.objects.create(user=user)
    client = APIClient()

    response = client.post(
        reverse("accounts:login"),
        {"email": "LOGIN@example.com", "password": PASSWORD},
        format="json",
    )
    assert response.status_code == status.HTTP_200_OK
    assert str(response.data["learner_id"]) == str(learner.id)
    session = LearnerSession.objects.get(learner=learner)
    assert session.kind == LearnerSession.Kind.ACCOUNT
    assert session.token_hash != response.data["token"]


def test_login_continues_guest_into_an_existing_account_with_no_learning_history():
    user = get_user_model().objects.create_user(
        username="continue@example.com",
        email="continue@example.com",
        password=PASSWORD,
    )
    empty_destination = Learner.objects.create(user=user)
    old_account_session, _old_account_token = LearnerSession.objects.issue(
        learner=empty_destination,
        kind=LearnerSession.Kind.ACCOUNT,
    )

    client = APIClient()
    guest = create_anonymous(
        client,
        onboarding_metadata={"diagnostic": "submitted"},
    )
    original_id = guest.data["learner_id"]
    old_guest_token = guest.data["token"]
    source_run = TutorRun.objects.create(
        learner_id=original_id,
        mode=TutorRunMode.LESSON,
        input_hash="b" * 64,
    )
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {old_guest_token}")

    response = client.post(
        reverse("accounts:login"),
        {"email": "CONTINUE@example.com", "password": PASSWORD},
        format="json",
    )

    assert response.status_code == status.HTTP_200_OK
    assert str(response.data["learner_id"]) == str(original_id)
    assert not Learner.objects.filter(pk=empty_destination.pk).exists()
    assert not LearnerSession.objects.filter(pk=old_account_session.pk).exists()
    learner = Learner.objects.get(pk=original_id)
    assert learner.user_id == user.pk
    assert learner.onboarding_metadata == {"diagnostic": "submitted"}
    source_run.refresh_from_db()
    assert source_run.learner_id == learner.pk
    transition = LearnerIdentityTransition.objects.get()
    assert transition.kind == LearnerIdentityTransition.Kind.CONTINUE_EXISTING_ACCOUNT
    assert str(transition.canonical_learner_id_snapshot) == str(original_id)
    assert str(transition.retired_learner_id_snapshot) == str(empty_destination.pk)

    assert client.get(reverse("accounts:me")).status_code == status.HTTP_401_UNAUTHORIZED
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['token']}")
    me = client.get(reverse("accounts:me"))
    assert me.status_code == status.HTTP_200_OK
    assert str(me.data["id"]) == str(original_id)


def test_login_refuses_dual_history_merge_and_keeps_guest_session_active():
    user = get_user_model().objects.create_user(
        username="history@example.com",
        email="history@example.com",
        password=PASSWORD,
    )
    destination = Learner.objects.create(user=user)
    destination_run = TutorRun.objects.create(
        learner=destination,
        mode=TutorRunMode.LESSON,
        input_hash="c" * 64,
    )
    client = APIClient()
    guest = create_anonymous(client, onboarding_metadata={"guest": "progress"})
    old_guest_token = guest.data["token"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {old_guest_token}")

    response = client.post(
        reverse("accounts:login"),
        {"email": "history@example.com", "password": PASSWORD},
        format="json",
    )

    assert response.status_code == status.HTTP_409_CONFLICT
    assert response.data["error"]["code"] == "account_history_conflict"
    assert Learner.objects.filter(pk=guest.data["learner_id"], user__isnull=True).exists()
    assert Learner.objects.filter(pk=destination.pk, user=user).exists()
    destination_run.refresh_from_db()
    assert destination_run.learner_id == destination.pk
    assert not LearnerIdentityTransition.objects.exists()

    me = client.get(reverse("accounts:me"))
    assert me.status_code == status.HTTP_200_OK
    assert str(me.data["id"]) == str(guest.data["learner_id"])


def test_login_refuses_to_discard_nondefault_destination_profile_state():
    user = get_user_model().objects.create_user(
        username="profile@example.com",
        email="profile@example.com",
        password=PASSWORD,
    )
    destination = Learner.objects.create(
        user=user,
        target_score=670,
        onboarding_metadata={"schedule": "saved"},
    )
    client = APIClient()
    guest = create_anonymous(client)
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {guest.data['token']}")

    response = client.post(
        reverse("accounts:login"),
        {"email": "profile@example.com", "password": PASSWORD},
        format="json",
    )

    assert response.status_code == status.HTTP_409_CONFLICT
    destination.refresh_from_db()
    assert destination.target_score == 670
    assert destination.onboarding_metadata == {"schedule": "saved"}
    assert client.get(reverse("accounts:me")).status_code == status.HTTP_200_OK
    assert not LearnerIdentityTransition.objects.exists()


def test_second_guest_cannot_replace_a_newly_canonical_account_learner():
    user = get_user_model().objects.create_user(
        username="stable@example.com",
        email="stable@example.com",
        password=PASSWORD,
    )
    Learner.objects.create(user=user)
    first_client = APIClient()
    first_guest = create_anonymous(
        first_client,
        daily_minutes=60,
        target_score=None,
        onboarding_metadata={},
    )
    first_client.credentials(HTTP_AUTHORIZATION=f"Bearer {first_guest.data['token']}")
    first_login = first_client.post(
        reverse("accounts:login"),
        {"email": "stable@example.com", "password": PASSWORD},
        format="json",
    )
    assert first_login.status_code == status.HTTP_200_OK

    second_client = APIClient()
    second_guest = create_anonymous(second_client)
    second_client.credentials(HTTP_AUTHORIZATION=f"Bearer {second_guest.data['token']}")
    second_login = second_client.post(
        reverse("accounts:login"),
        {"email": "stable@example.com", "password": PASSWORD},
        format="json",
    )

    assert second_login.status_code == status.HTTP_409_CONFLICT
    assert str(Learner.objects.get(user=user).pk) == str(first_guest.data["learner_id"])
    assert LearnerIdentityTransition.objects.count() == 1
    second_me = second_client.get(reverse("accounts:me"))
    assert second_me.status_code == status.HTTP_200_OK
    assert str(second_me.data["id"]) == str(second_guest.data["learner_id"])


def test_bad_password_does_not_consume_a_presented_guest_session():
    get_user_model().objects.create_user(
        username="password@example.com",
        email="password@example.com",
        password=PASSWORD,
    )
    client = APIClient()
    guest = create_anonymous(client)
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {guest.data['token']}")

    response = client.post(
        reverse("accounts:login"),
        {"email": "password@example.com", "password": "incorrect password"},
        format="json",
    )

    assert response.status_code == status.HTTP_403_FORBIDDEN
    assert client.get(reverse("accounts:me")).status_code == status.HTTP_200_OK
    session = LearnerSession.objects.get(
        token_hash=LearnerSession.objects.hash_token(guest.data["token"])
    )
    assert session.revoked_at is None


def test_identity_transition_audit_is_append_only():
    client = APIClient()
    guest = create_anonymous(client)
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {guest.data['token']}")
    response = client.post(
        reverse("accounts:claim"),
        {"email": "audit@example.com", "password": PASSWORD},
        format="json",
    )
    assert response.status_code == status.HTTP_200_OK
    transition = LearnerIdentityTransition.objects.get()

    transition.kind = LearnerIdentityTransition.Kind.REGISTER_NEW_ACCOUNT
    with pytest.raises(DjangoValidationError):
        transition.save()
    with pytest.raises(DjangoValidationError):
        LearnerIdentityTransition.objects.filter(pk=transition.pk).update(
            kind=LearnerIdentityTransition.Kind.REGISTER_NEW_ACCOUNT
        )
    with pytest.raises(DjangoValidationError):
        LearnerIdentityTransition.objects.filter(pk=transition.pk).delete()
    with pytest.raises(DjangoValidationError):
        transition.delete()


def test_ai_tutor_consent_is_explicit_versioned_and_revocable(settings):
    client = APIClient()
    guest = create_anonymous(client)
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {guest.data['token']}")
    url = reverse("accounts:ai-tutor-consent")

    stale = client.post(
        url,
        {"granted": True, "consent_version": "old-version"},
        format="json",
    )
    assert stale.status_code == status.HTTP_400_BAD_REQUEST

    granted = client.post(
        url,
        {"granted": True, "consent_version": settings.AI_CONSENT_VERSION},
        format="json",
    )
    assert granted.status_code == status.HTTP_200_OK
    assert granted.data["granted"] is True
    learner = Learner.objects.get(id=guest.data["learner_id"])
    assert learner.ai_tutor_consent_at is not None

    revoked = client.post(url, {"granted": False}, format="json")
    assert revoked.status_code == status.HTTP_200_OK
    assert revoked.data["granted"] is False
    learner.refresh_from_db()
    assert learner.ai_tutor_consent_at is None


def test_learner_preferences_can_be_updated_without_exposing_identity_fields():
    client = APIClient()
    guest = create_anonymous(client)
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {guest.data['token']}")

    updated = client.patch(
        reverse("accounts:me"),
        {
            "timezone": "Europe/London",
            "daily_minutes": 45,
            "target_score": 650,
            "onboarding_metadata": {"pace": "steady"},
            "ai_tutor_consent_version": "must-not-be-writable",
        },
        format="json",
    )

    assert updated.status_code == status.HTTP_200_OK
    assert updated.data["timezone"] == "Europe/London"
    assert updated.data["daily_minutes"] == 45
    assert updated.data["target_score"] == 650
    learner = Learner.objects.get(pk=guest.data["learner_id"])
    assert learner.onboarding_metadata == {"pace": "steady"}
    assert learner.ai_tutor_consent_version == ""

    invalid = client.patch(
        reverse("accounts:me"),
        {"timezone": "Not/A-Timezone", "daily_minutes": 0},
        format="json",
    )
    assert invalid.status_code == status.HTTP_400_BAD_REQUEST

    zero_target = client.patch(
        reverse("accounts:me"),
        {"target_score": 0},
        format="json",
    )
    assert zero_target.status_code == status.HTTP_400_BAD_REQUEST
    assert "target_score" in zero_target.data["error"]["detail"]


def test_registered_account_deletion_requires_confirmation_and_current_password():
    client = APIClient()
    registered = client.post(
        reverse("accounts:register"),
        {"email": "delete@example.com", "password": PASSWORD},
        format="json",
    )
    learner_id = registered.data["learner_id"]
    user_id = Learner.objects.get(pk=learner_id).user_id
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {registered.data['token']}")

    assert client.post(reverse("accounts:delete-me"), {}, format="json").status_code == 400
    wrong = client.post(
        reverse("accounts:delete-me"),
        {"confirmation": "DELETE", "current_password": "wrong-password"},
        format="json",
    )
    assert wrong.status_code == status.HTTP_400_BAD_REQUEST
    assert Learner.objects.filter(pk=learner_id).exists()

    deleted = client.post(
        reverse("accounts:delete-me"),
        {"confirmation": "DELETE", "current_password": PASSWORD},
        format="json",
    )
    assert deleted.status_code == status.HTTP_204_NO_CONTENT
    assert not Learner.objects.filter(pk=learner_id).exists()
    assert not get_user_model().objects.filter(pk=user_id).exists()
    assert client.get(reverse("accounts:me")).status_code == status.HTTP_401_UNAUTHORIZED


def test_expired_guest_cleanup_observes_grace_period_and_never_deletes_active_guest():
    client = APIClient()
    expired = create_anonymous(client)
    active = create_anonymous(client)
    now = timezone.now()
    LearnerSession.objects.filter(learner_id=expired.data["learner_id"]).update(
        expires_at=now - timedelta(days=8)
    )

    result = purge_expired_guest_learners(grace_days=7, now=now)

    assert result == {"seen": 1, "deleted": 1, "skipped": 0}
    assert not Learner.objects.filter(pk=expired.data["learner_id"]).exists()
    assert Learner.objects.filter(pk=active.data["learner_id"]).exists()
