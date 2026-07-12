from __future__ import annotations

from django.conf import settings
from django.contrib.auth import (
    authenticate,
    get_user_model,
)
from django.contrib.auth import (
    logout as django_logout,
)
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework import permissions, status
from rest_framework.exceptions import AuthenticationFailed, ValidationError
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from accounts.authentication import GuestTokenAuthentication
from accounts.models import Learner, LearnerSession
from accounts.serializers import (
    AITutorConsentSerializer,
    AnonymousLearnerSerializer,
    ClaimSerializer,
    DeleteAccountSerializer,
    LearnerPreferencesUpdateSerializer,
    LearnerSerializer,
    LoginSerializer,
    RegistrationSerializer,
)
from accounts.services import (
    LearnerDeletionAuthenticationError,
    LearnerDeletionError,
    delete_learner_data,
)

User = get_user_model()


def _token_payload(learner: Learner, session: LearnerSession, raw_token: str) -> dict:
    return {
        "token": raw_token,
        "token_type": GuestTokenAuthentication.keyword,
        "expires_at": session.expires_at,
        "learner_id": learner.pk,
        "learner": LearnerSerializer(learner).data,
    }


def _create_user(*, email: str, password: str):
    try:
        return User.objects.create_user(username=email, email=email, password=password)
    except IntegrityError as exc:
        raise ValidationError({"email": "An account with this email already exists."}) from exc


class AnonymousLearnerView(APIView):
    serializer_class = AnonymousLearnerSerializer
    permission_classes = (permissions.AllowAny,)
    authentication_classes = ()
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "auth_anonymous"

    @transaction.atomic
    def post(self, request) -> Response:
        serializer = AnonymousLearnerSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        learner = Learner.objects.create(**serializer.validated_data)
        session, raw_token = LearnerSession.objects.issue(
            learner=learner,
            kind=LearnerSession.Kind.ANONYMOUS,
        )
        return Response(_token_payload(learner, session, raw_token), status=status.HTTP_201_CREATED)


class RegisterView(APIView):
    serializer_class = RegistrationSerializer
    permission_classes = (permissions.AllowAny,)
    authentication_classes = ()
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "auth_register"

    @transaction.atomic
    def post(self, request) -> Response:
        serializer = RegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        user = _create_user(email=data.pop("email"), password=data.pop("password"))
        learner = Learner.objects.create(user=user, **data)
        session, raw_token = LearnerSession.objects.issue(
            learner=learner,
            kind=LearnerSession.Kind.ACCOUNT,
        )
        return Response(_token_payload(learner, session, raw_token), status=status.HTTP_201_CREATED)


class LoginView(APIView):
    serializer_class = LoginSerializer
    permission_classes = (permissions.AllowAny,)
    authentication_classes = ()
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "auth_login"

    def post(self, request) -> Response:
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]
        authenticated_user = authenticate(
            request=request,
            username=email,
            password=serializer.validated_data["password"],
        )
        if authenticated_user is None:
            raise AuthenticationFailed("Invalid email or password.")
        learner, _created = Learner.objects.get_or_create(user=authenticated_user)
        session, raw_token = LearnerSession.objects.issue(
            learner=learner,
            kind=LearnerSession.Kind.ACCOUNT,
        )
        return Response(_token_payload(learner, session, raw_token))


class ClaimView(APIView):
    serializer_class = ClaimSerializer
    permission_classes = (permissions.IsAuthenticated,)
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "auth_claim"

    @transaction.atomic
    def post(self, request) -> Response:
        request_learner = request.user
        request_session = request.auth
        if not isinstance(request_learner, Learner) or not isinstance(
            request_session, LearnerSession
        ):
            raise ValidationError("Claiming requires an anonymous learner token.")
        learner = Learner.objects.select_for_update().get(pk=request_learner.pk)
        current_session = LearnerSession.objects.select_for_update().get(pk=request_session.pk)
        if (
            current_session.learner_id != learner.pk
            or current_session.kind != LearnerSession.Kind.ANONYMOUS
            or learner.user_id is not None
        ):
            raise ValidationError("Only an unclaimed anonymous learner can be claimed.")
        if current_session.revoked_at is not None or current_session.is_expired():
            raise AuthenticationFailed("The anonymous learner token is no longer valid.")

        serializer = ClaimSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = _create_user(**serializer.validated_data)
        learner.user = user
        learner.save(update_fields=("user", "updated_at"))
        revoked_at = timezone.now()
        LearnerSession.objects.filter(
            learner=learner,
            kind=LearnerSession.Kind.ANONYMOUS,
            revoked_at__isnull=True,
        ).exclude(pk=current_session.pk).update(
            revoked_at=revoked_at,
            updated_at=revoked_at,
        )
        current_session.revoke(at=revoked_at)
        replacement, raw_token = LearnerSession.objects.issue(
            learner=learner,
            kind=LearnerSession.Kind.ACCOUNT,
        )
        return Response(_token_payload(learner, replacement, raw_token))


class LogoutView(APIView):
    serializer_class = LearnerSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request) -> Response:
        if isinstance(request.auth, LearnerSession):
            request.auth.revoke()
        else:
            django_logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    serializer_class = LearnerSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request) -> Response:
        if isinstance(request.user, Learner):
            learner = request.user
        else:
            try:
                learner = request.user.learner_profile
            except (AttributeError, Learner.DoesNotExist) as exc:
                raise AuthenticationFailed(
                    "No learner profile is attached to this account."
                ) from exc
        return Response(LearnerSerializer(learner).data)

    @transaction.atomic
    def patch(self, request) -> Response:
        serializer = LearnerPreferencesUpdateSerializer(
            data=request.data,
            partial=True,
        )
        serializer.is_valid(raise_exception=True)
        learner = Learner.objects.select_for_update().get(pk=request.user.pk)
        for field, value in serializer.validated_data.items():
            setattr(learner, field, value)
        if serializer.validated_data:
            learner.save(update_fields=(*serializer.validated_data.keys(), "updated_at"))
        return Response(LearnerSerializer(learner).data)


class DeleteMeView(APIView):
    serializer_class = DeleteAccountSerializer

    def post(self, request) -> Response:
        serializer = DeleteAccountSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            delete_learner_data(
                learner_id=request.user.pk,
                current_password=serializer.validated_data.get("current_password"),
            )
        except LearnerDeletionAuthenticationError as exc:
            raise ValidationError({"current_password": str(exc)}) from exc
        except LearnerDeletionError as exc:
            raise ValidationError(str(exc)) from exc
        return Response(status=status.HTTP_204_NO_CONTENT)


class AITutorConsentView(APIView):
    serializer_class = AITutorConsentSerializer

    @transaction.atomic
    def post(self, request) -> Response:
        serializer = AITutorConsentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        learner = Learner.objects.select_for_update().get(pk=request.user.pk)
        if serializer.validated_data["granted"]:
            version = serializer.validated_data.get("consent_version", "")
            if version != getattr(settings, "AI_CONSENT_VERSION", ""):
                raise ValidationError(
                    {"consent_version": "Consent must match the currently published version."}
                )
            learner.ai_tutor_consent_at = timezone.now()
            learner.ai_tutor_consent_version = version
        else:
            learner.ai_tutor_consent_at = None
            learner.ai_tutor_consent_version = ""
        learner.save(
            update_fields=(
                "ai_tutor_consent_at",
                "ai_tutor_consent_version",
                "updated_at",
            )
        )
        return Response(
            {
                "granted": learner.ai_tutor_consent_at is not None,
                "consent_version": learner.ai_tutor_consent_version,
                "consented_at": learner.ai_tutor_consent_at,
            }
        )
