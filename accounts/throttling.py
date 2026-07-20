from __future__ import annotations

import base64
import hashlib
import hmac
import re
from typing import Any

from django.conf import settings
from rest_framework.throttling import ScopedRateThrottle

GATEWAY_IDENTITY_META_KEY = "HTTP_X_CLARITY_CLIENT_IDENTITY"
_CLIENT_ID_PATTERN = re.compile(r"^[0-9a-f]{32}$")
_SIGNATURE_PATTERN = re.compile(r"^[A-Za-z0-9_-]{43}$")


def _verified_gateway_identity(request: Any) -> str | None:
    secret = str(getattr(settings, "GATEWAY_CLIENT_IDENTITY_SECRET", "")).strip()
    if len(secret.encode("utf-8")) < 32:
        return None
    header = str(request.META.get(GATEWAY_IDENTITY_META_KEY, "")).strip()
    if len(header) > 128:
        return None
    try:
        version, client_id, signature = header.split(".")
    except ValueError:
        return None
    if (
        version != "v1"
        or _CLIENT_ID_PATTERN.fullmatch(client_id) is None
        or _SIGNATURE_PATTERN.fullmatch(signature) is None
    ):
        return None
    digest = hmac.new(
        secret.encode("utf-8"),
        f"header:v1:{client_id}".encode(),
        hashlib.sha256,
    ).digest()
    expected = base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")
    if not hmac.compare_digest(signature, expected):
        return None
    return client_id


def gateway_identity_header_is_valid_or_absent(request: Any) -> bool:
    """Reject a present-but-invalid signer header while allowing direct API traffic."""

    header = str(request.META.get(GATEWAY_IDENTITY_META_KEY, "")).strip()
    return not header or _verified_gateway_identity(request) is not None


def _direct_remote_identity(request: Any) -> str:
    """Return a cache-safe direct-client identity without trusting proxy headers."""

    remote_addr = str(request.META.get("REMOTE_ADDR", "")).strip() or "unknown"
    return hashlib.sha256(remote_addr.encode("utf-8")).hexdigest()


class TrustedGatewayScopedRateThrottle(ScopedRateThrottle):
    """Scope anonymous auth limits per verified gateway client or direct socket peer."""

    def get_cache_key(self, request: Any, view: Any) -> str | None:
        if not self.scope:
            return None
        user = getattr(request, "user", None)
        if user is not None and bool(getattr(user, "is_authenticated", False)):
            identity = f"user:{user.pk}"
        else:
            gateway_identity = _verified_gateway_identity(request)
            identity = (
                f"gateway:{gateway_identity}"
                if gateway_identity is not None
                else f"direct:{_direct_remote_identity(request)}"
            )
        return self.cache_format % {"scope": self.scope, "ident": identity}


class GatewayPeerSafetyThrottle(ScopedRateThrottle):
    """Coarse last-resort ceiling that a rotated client cookie cannot evade.

    The backend deliberately keys this bucket from the directly connected socket
    peer. Behind the web gateway this is a shared gateway-wide bucket; for direct
    API traffic it is a per-network-peer bucket. Forwarded headers are never used.
    """

    scope_attr = "gateway_safety_scope"

    def get_cache_key(self, request: Any, view: Any) -> str:
        identity = f"peer:{_direct_remote_identity(request)}"
        return self.cache_format % {"scope": self.scope, "ident": identity}
