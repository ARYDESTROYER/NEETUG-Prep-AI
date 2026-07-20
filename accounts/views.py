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
from rest_framework.exceptions import APIException, AuthenticationFailed, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.authentication import GuestTokenAuthentication
from accounts.models import Learner, LearnerIdentityTransition, LearnerSession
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
    LearnerIdentityConflict,
    LearnerIdentityTransitionError,
    continue_guest_as_account,
    delete_learner_data,
)
from accounts.throttling import GatewayPeerSafetyThrottle, TrustedGatewayScopedRateThrottle

User = get_user_model()


class AccountContinuationConflict(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = (
        "This account already has learning history. Your guest progress remains active and "
        "unchanged; explicit history reconciliation is required."
    )
    default_code = "account_history_conflict"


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


def _optional_anonymous_identity(request) -> tuple[Learner, LearnerSession] | None:
    """Resolve a usable guest bearer without making public auth routes depend on it.

    Invalid, expired, or account tokens must not prevent a user with valid credentials
    from logging in. A valid anonymous token is returned only as an optional continuation
    capability.
    """

    try:
        identity = GuestTokenAuthentication().authenticate(request)
    except AuthenticationFailed:
        return None
    if identity is None:
        return None
    learner, session = identity
    if session.kind != LearnerSession.Kind.ANONYMOUS or learner.user_id is not None:
        return None
    return learner, session


class AnonymousLearnerView(APIView):
    serializer_class = AnonymousLearnerSerializer
    permission_classes = (permissions.AllowAny,)
    authentication_classes = ()
    throttle_classes = (TrustedGatewayScopedRateThrottle, GatewayPeerSafetyThrottle)
    throttle_scope = "auth_anonymous"
    gateway_safety_scope = "auth_gateway_safety"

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
    throttle_classes = (TrustedGatewayScopedRateThrottle, GatewayPeerSafetyThrottle)
    throttle_scope = "auth_register"
    gateway_safety_scope = "auth_gateway_safety"

    @transaction.atomic
    def post(self, request) -> Response:
        serializer = RegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        user = _create_user(email=data.pop("email"), password=data.pop("password"))
        guest_identity = _optional_anonymous_identity(request)
        if guest_identity is not None:
            guest, guest_session = guest_identity
            explicit_preferences = {
                field: data[field]
                for field in ("timezone", "daily_minutes", "target_score", "onboarding_metadata")
                if field in request.data and field in data
            }
            try:
                transition = continue_guest_as_account(
                    guest_learner_id=guest.pk,
                    guest_session_id=guest_session.pk,
                    user_id=user.pk,
                    kind=LearnerIdentityTransition.Kind.REGISTER_NEW_ACCOUNT,
                    preference_updates=explicit_preferences,
                )
            except LearnerIdentityTransitionError as exc:
                raise ValidationError(str(exc)) from exc
            return Response(
                _token_payload(
                    transition.learner,
                    transition.session,
                    transition.raw_token,
                ),
                status=status.HTTP_201_CREATED,
            )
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
    throttle_classes = (TrustedGatewayScopedRateThrottle, GatewayPeerSafetyThrottle)
    throttle_scope = "auth_login"
    gateway_safety_scope = "auth_gateway_safety"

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
        guest_identity = _optional_anonymous_identity(request)
        if guest_identity is not None:
            guest, guest_session = guest_identity
            try:
                transition = continue_guest_as_account(
                    guest_learner_id=guest.pk,
                    guest_session_id=guest_session.pk,
                    user_id=authenticated_user.pk,
                    kind=LearnerIdentityTransition.Kind.CONTINUE_EXISTING_ACCOUNT,
                )
            except LearnerIdentityConflict as exc:
                raise AccountContinuationConflict() from exc
            except LearnerIdentityTransitionError as exc:
                raise AuthenticationFailed(str(exc)) from exc
            return Response(
                _token_payload(
                    transition.learner,
                    transition.session,
                    transition.raw_token,
                )
            )
        learner, _created = Learner.objects.get_or_create(user=authenticated_user)
        session, raw_token = LearnerSession.objects.issue(
            learner=learner,
            kind=LearnerSession.Kind.ACCOUNT,
        )
        return Response(_token_payload(learner, session, raw_token))


class ClaimView(APIView):
    serializer_class = ClaimSerializer
    permission_classes = (permissions.IsAuthenticated,)
    throttle_classes = (TrustedGatewayScopedRateThrottle, GatewayPeerSafetyThrottle)
    throttle_scope = "auth_claim"
    gateway_safety_scope = "auth_gateway_safety"

    @transaction.atomic
    def post(self, request) -> Response:
        request_learner = request.user
        request_session = request.auth
        if not isinstance(request_learner, Learner) or not isinstance(
            request_session, LearnerSession
        ):
            raise ValidationError("Claiming requires an anonymous learner token.")
        serializer = ClaimSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = _create_user(**serializer.validated_data)
        try:
            transition = continue_guest_as_account(
                guest_learner_id=request_learner.pk,
                guest_session_id=request_session.pk,
                user_id=user.pk,
                kind=LearnerIdentityTransition.Kind.CLAIM_NEW_ACCOUNT,
            )
        except LearnerIdentityTransitionError as exc:
            raise ValidationError(str(exc)) from exc
        return Response(
            _token_payload(
                transition.learner,
                transition.session,
                transition.raw_token,
            )
        )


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
