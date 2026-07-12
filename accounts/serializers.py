from __future__ import annotations

from typing import Any, cast
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.contrib.auth import get_user_model, password_validation
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import models
from rest_framework import serializers

from accounts.models import Learner

User = get_user_model()


class LearnerSerializer(serializers.ModelSerializer):
    email = serializers.SerializerMethodField()
    is_registered = serializers.BooleanField(read_only=True)

    class Meta:
        model = Learner
        fields = (
            "id",
            "email",
            "is_registered",
            "timezone",
            "daily_minutes",
            "target_score",
            "onboarding_metadata",
            "ai_tutor_consent_at",
            "ai_tutor_consent_version",
            "created_at",
        )
        read_only_fields = fields

    def get_email(self, obj: Learner) -> str | None:
        return obj.user.email if obj.user_id else None


class LearnerPreferencesMixin(serializers.Serializer):
    timezone = serializers.CharField(max_length=64, default="Asia/Kolkata")
    daily_minutes = serializers.IntegerField(min_value=5, max_value=1440, default=60)
    target_score = serializers.IntegerField(
        min_value=0, max_value=720, allow_null=True, required=False
    )
    onboarding_metadata = serializers.JSONField(required=False, default=dict)

    def validate_timezone(self, value: str) -> str:
        try:
            ZoneInfo(value)
        except ZoneInfoNotFoundError as exc:
            raise serializers.ValidationError("Enter a valid IANA timezone.") from exc
        return value

    def validate_onboarding_metadata(self, value):
        if not isinstance(value, dict):
            raise serializers.ValidationError("Must be a JSON object.")
        return value


class AnonymousLearnerSerializer(LearnerPreferencesMixin):
    pass


class LearnerPreferencesUpdateSerializer(LearnerPreferencesMixin):
    pass


class CredentialsMixin(serializers.Serializer):
    email = serializers.EmailField(max_length=254)
    password = serializers.CharField(max_length=128, trim_whitespace=False, write_only=True)

    def validate_email(self, value: str) -> str:
        normalized = User.objects.normalize_email(value).lower()
        username_field = cast(
            "models.CharField[Any, Any]", User._meta.get_field(User.USERNAME_FIELD)
        )
        if username_field.max_length and len(normalized) > username_field.max_length:
            raise serializers.ValidationError(
                f"Email must be at most {username_field.max_length} characters."
            )
        return normalized


def _validate_new_account(attrs):
    email = attrs["email"]
    if (
        User.objects.filter(username__iexact=email).exists()
        or User.objects.filter(email__iexact=email).exists()
    ):
        raise serializers.ValidationError({"email": "An account with this email already exists."})
    candidate = User(username=email, email=email)
    try:
        password_validation.validate_password(attrs["password"], user=candidate)
    except DjangoValidationError as exc:
        raise serializers.ValidationError({"password": list(exc.messages)}) from exc
    return attrs


class RegistrationSerializer(CredentialsMixin, LearnerPreferencesMixin):
    def validate(self, attrs):
        attrs = super().validate(attrs)
        return _validate_new_account(attrs)


class LoginSerializer(CredentialsMixin):
    pass


class ClaimSerializer(CredentialsMixin):
    def validate(self, attrs):
        attrs = super().validate(attrs)
        return _validate_new_account(attrs)


class AITutorConsentSerializer(serializers.Serializer):
    granted = serializers.BooleanField()
    consent_version = serializers.CharField(max_length=32, required=False, allow_blank=True)


class DeleteAccountSerializer(serializers.Serializer):
    confirmation = serializers.ChoiceField(choices=("DELETE",))
    current_password = serializers.CharField(
        max_length=128,
        trim_whitespace=False,
        write_only=True,
        required=False,
        allow_blank=True,
    )
