from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import timedelta
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import IntegrityError, models, transaction
from django.utils import timezone

from common.models import UUIDTimeStampedModel


class Learner(UUIDTimeStampedModel):
    """A stable educational identity, deliberately independent of login credentials."""

    user: Any = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        related_name="learner_profile",
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
    )
    timezone: Any = models.CharField(max_length=64, default="Asia/Kolkata")
    daily_minutes: Any = models.PositiveSmallIntegerField(
        default=60,
        validators=[MinValueValidator(5), MaxValueValidator(1440)],
    )
    target_score: Any = models.PositiveSmallIntegerField(
        blank=True,
        null=True,
        validators=[MinValueValidator(1), MaxValueValidator(720)],
    )
    onboarding_metadata = models.JSONField(default=dict, blank=True)
    ai_tutor_consent_at: Any = models.DateTimeField(blank=True, null=True)
    ai_tutor_consent_version: Any = models.CharField(max_length=32, blank=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self) -> str:
        return f"Learner {self.pk}"

    @property
    def is_authenticated(self) -> bool:
        """Allow a learner returned by DRF authentication to satisfy IsAuthenticated."""

        return True

    @property
    def is_anonymous(self) -> bool:
        return False

    @property
    def is_registered(self) -> bool:
        return self.user_id is not None

    @property
    def is_active(self) -> bool:
        return self.user_id is None or bool(self.user and self.user.is_active)

    @property
    def is_staff(self) -> bool:
        return bool(self.user_id and self.user and self.user.is_staff)

    def clean(self) -> None:
        super().clean()
        try:
            ZoneInfo(self.timezone)
        except ZoneInfoNotFoundError as exc:
            raise ValidationError({"timezone": "Enter a valid IANA timezone."}) from exc
        if not isinstance(self.onboarding_metadata, dict):
            raise ValidationError({"onboarding_metadata": "Must be a JSON object."})


class LearnerSessionManager(models.Manager["LearnerSession"]):
    token_bytes = 32

    @staticmethod
    def hash_token(raw_token: str) -> str:
        return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()

    def issue(
        self,
        *,
        learner: Learner,
        kind: str,
        ttl: timedelta | None = None,
        expires_at=None,
    ) -> tuple[LearnerSession, str]:
        """Create a session and return its raw token exactly once.

        Only a SHA-256 digest is persisted. The random token has 256 bits of entropy,
        making a database disclosure insufficient to recover usable credentials.
        """

        if kind not in LearnerSession.Kind.values:
            raise ValueError("Unknown learner session kind")
        if expires_at is None:
            if ttl is None:
                days_setting = (
                    "GUEST_TOKEN_TTL_DAYS"
                    if kind == LearnerSession.Kind.ANONYMOUS
                    else "ACCOUNT_TOKEN_TTL_DAYS"
                )
                ttl = timedelta(days=int(getattr(settings, days_setting, 30)))
            expires_at = timezone.now() + ttl

        for _attempt in range(3):
            raw_token = secrets.token_urlsafe(self.token_bytes)
            try:
                with transaction.atomic():
                    session = self.create(
                        learner=learner,
                        kind=kind,
                        token_hash=self.hash_token(raw_token),
                        expires_at=expires_at,
                    )
            except IntegrityError:
                # A collision is astronomically unlikely, but retry without leaking it.
                continue
            return session, raw_token
        raise RuntimeError("Unable to allocate a unique learner session token")

    def resolve(self, raw_token: str) -> LearnerSession | None:
        if not raw_token or len(raw_token) > 512:
            return None
        candidate_hash = self.hash_token(raw_token)
        try:
            session = self.select_related("learner", "learner__user").get(token_hash=candidate_hash)
        except self.model.DoesNotExist:
            return None
        if not hmac.compare_digest(session.token_hash, candidate_hash):
            return None
        return session


class LearnerSession(UUIDTimeStampedModel):
    class Kind(models.TextChoices):
        ANONYMOUS = "ANONYMOUS", "Anonymous"
        ACCOUNT = "ACCOUNT", "Account"

    learner: Any = models.ForeignKey(Learner, related_name="sessions", on_delete=models.CASCADE)
    kind: Any = models.CharField(max_length=16, choices=Kind.choices)
    token_hash: Any = models.CharField(max_length=64, unique=True, editable=False)
    expires_at: Any = models.DateTimeField(db_index=True)
    revoked_at: Any = models.DateTimeField(blank=True, null=True, db_index=True)
    last_used_at: Any = models.DateTimeField(blank=True, null=True)

    objects = LearnerSessionManager()

    class Meta:
        ordering = ("-created_at",)
        indexes = [
            models.Index(fields=("learner", "kind", "revoked_at"), name="acct_session_owner_idx")
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(kind__in=("ANONYMOUS", "ACCOUNT")),
                name="acct_session_valid_kind",
            )
        ]

    def __str__(self) -> str:
        return f"{self.get_kind_display()} session for {self.learner_id}"

    def revoke(self, *, at=None) -> None:
        if self.revoked_at is not None:
            return
        self.revoked_at = at or timezone.now()
        self.save(update_fields=("revoked_at", "updated_at"))

    def mark_used(self, *, at=None) -> None:
        self.last_used_at = at or timezone.now()
        type(self).objects.filter(pk=self.pk).update(last_used_at=self.last_used_at)

    def is_expired(self, *, at=None) -> bool:
        return self.expires_at <= (at or timezone.now())

    @property
    def is_valid(self) -> bool:
        return self.revoked_at is None and not self.is_expired() and self.learner.is_active


class LearnerIdentityTransitionQuerySet(models.QuerySet):
    """Keep identity-continuation audit records append-only."""

    def update(self, **kwargs: Any) -> int:
        raise ValidationError("Learner identity transition records are append-only.")

    def bulk_update(
        self,
        objs: Any,
        fields: Any,
        batch_size: int | None = None,
    ) -> int:
        raise ValidationError("Learner identity transition records are append-only.")

    def delete(self) -> tuple[int, dict[str, int]]:
        raise ValidationError("Learner identity transition records are append-only.")


LearnerIdentityTransitionManager: Any = models.Manager.from_queryset(
    LearnerIdentityTransitionQuerySet
)


class LearnerIdentityTransition(UUIDTimeStampedModel):
    """Content-free audit evidence for a guest-to-account identity transition.

    The snapshots deliberately contain no email, credential, question content, or
    learner-authored text. They survive later learner deletion as de-identified
    operational evidence that the identity boundary changed.
    """

    class Kind(models.TextChoices):
        CLAIM_NEW_ACCOUNT = "CLAIM_NEW_ACCOUNT", "Claim new account"
        REGISTER_NEW_ACCOUNT = "REGISTER_NEW_ACCOUNT", "Register new account"
        CONTINUE_EXISTING_ACCOUNT = (
            "CONTINUE_EXISTING_ACCOUNT",
            "Continue into existing account",
        )

    kind: Any = models.CharField(max_length=32, choices=Kind.choices)
    canonical_learner_id_snapshot: Any = models.UUIDField()
    retired_learner_id_snapshot: Any = models.UUIDField(null=True, blank=True)
    request_session_id_snapshot: Any = models.UUIDField(unique=True)

    objects: Any = LearnerIdentityTransitionManager()

    class Meta:
        base_manager_name = "objects"
        default_manager_name = "objects"
        ordering = ("created_at",)
        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    kind__in=(
                        "CLAIM_NEW_ACCOUNT",
                        "REGISTER_NEW_ACCOUNT",
                        "CONTINUE_EXISTING_ACCOUNT",
                    )
                ),
                name="acct_identity_transition_kind_valid",
            )
        ]

    def save(self, *args: Any, **kwargs: Any) -> None:
        if self.pk and type(self).objects.filter(pk=self.pk).exists():
            raise ValidationError("Learner identity transition records are append-only.")
        super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> tuple[int, dict[str, int]]:
        raise ValidationError("Learner identity transition records are append-only.")
