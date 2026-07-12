from __future__ import annotations

from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.exceptions import AuthenticationFailed

from accounts.models import LearnerSession


class GuestTokenAuthentication(BaseAuthentication):
    """Authenticate both guest and account learners with a hashed opaque token."""

    keyword = "Bearer"

    def authenticate(self, request):
        raw_token, used_guest_header = self._extract_token(request)
        if raw_token is None:
            return None

        session = LearnerSession.objects.resolve(raw_token)
        if session is None:
            raise AuthenticationFailed("Invalid access token.")
        if used_guest_header and session.kind != LearnerSession.Kind.ANONYMOUS:
            raise AuthenticationFailed("X-Guest-Token only accepts anonymous sessions.")
        if session.revoked_at is not None:
            raise AuthenticationFailed("This access token has been revoked.")
        if session.is_expired():
            raise AuthenticationFailed("This access token has expired.")
        if (session.kind == LearnerSession.Kind.ACCOUNT and session.learner.user_id is None) or (
            session.kind == LearnerSession.Kind.ANONYMOUS and session.learner.user_id is not None
        ):
            raise AuthenticationFailed("This access token no longer matches the learner identity.")
        if not session.learner.is_active:
            raise AuthenticationFailed("This learner account is inactive.")

        session.mark_used()
        return session.learner, session

    def authenticate_header(self, request) -> str:
        return self.keyword

    def _extract_token(self, request) -> tuple[str | None, bool]:
        parts = get_authorization_header(request).split()
        if parts:
            if parts[0].lower() != self.keyword.lower().encode("ascii"):
                return None, False
            if len(parts) != 2:
                raise AuthenticationFailed("Authorization must be 'Bearer <token>'.")
            try:
                return parts[1].decode("ascii"), False
            except UnicodeDecodeError as exc:
                raise AuthenticationFailed("Access tokens must contain ASCII characters.") from exc

        guest_token = request.META.get("HTTP_X_GUEST_TOKEN", "").strip()
        return (guest_token or None), bool(guest_token)


LearnerTokenAuthentication = GuestTokenAuthentication
