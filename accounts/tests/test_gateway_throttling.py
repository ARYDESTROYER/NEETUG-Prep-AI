import base64
import hashlib
import hmac
from types import SimpleNamespace
from uuid import uuid4

import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from accounts.throttling import GatewayPeerSafetyThrottle
from assessments.views import QuestionMessageView
from tutor.views import AdaptLessonView

pytestmark = pytest.mark.django_db

TEST_GATEWAY_SECRET = "test-only-shared-gateway-identity-secret-64-bytes-long-value"


def _signed_gateway_identity(client_id: str) -> str:
    digest = hmac.new(
        TEST_GATEWAY_SECRET.encode(),
        f"header:v1:{client_id}".encode(),
        hashlib.sha256,
    ).digest()
    signature = base64.urlsafe_b64encode(digest).decode().rstrip("=")
    return f"v1.{client_id}.{signature}"


def _invalid_registration(client: APIClient, **headers):
    return client.post(reverse("accounts:register"), {}, format="json", **headers)


def test_verified_gateway_clients_do_not_share_the_auth_throttle(settings):
    settings.GATEWAY_CLIENT_IDENTITY_SECRET = TEST_GATEWAY_SECRET
    remote_addr = f"shared-gateway-{uuid4().hex}"
    first_id = uuid4().hex
    second_id = uuid4().hex
    first_headers = {
        "HTTP_X_CLARITY_CLIENT_IDENTITY": _signed_gateway_identity(first_id),
        "REMOTE_ADDR": remote_addr,
    }

    for _ in range(10):
        assert _invalid_registration(APIClient(), **first_headers).status_code == 400
    assert (
        _invalid_registration(APIClient(), **first_headers).status_code
        == status.HTTP_429_TOO_MANY_REQUESTS
    )

    second = _invalid_registration(
        APIClient(),
        HTTP_X_CLARITY_CLIENT_IDENTITY=_signed_gateway_identity(second_id),
        REMOTE_ADDR=remote_addr,
    )
    assert second.status_code == status.HTTP_400_BAD_REQUEST


def test_present_but_invalid_gateway_identity_fails_closed(settings):
    settings.GATEWAY_CLIENT_IDENTITY_SECRET = TEST_GATEWAY_SECRET
    remote_addr = f"direct-peer-{uuid4().hex}"

    rejected = _invalid_registration(
        APIClient(),
        HTTP_X_CLARITY_CLIENT_IDENTITY=f"v1.{uuid4().hex}.{'A' * 43}",
        HTTP_X_FORWARDED_FOR="198.51.100.99",
        REMOTE_ADDR=remote_addr,
    )
    assert rejected.status_code == status.HTTP_503_SERVICE_UNAVAILABLE
    assert rejected.json() == {
        "detail": "The gateway identity configuration could not be verified."
    }
    assert rejected.headers["Cache-Control"] == "no-store"

    independent_direct_peer = _invalid_registration(
        APIClient(),
        HTTP_X_FORWARDED_FOR="198.51.100.99",
        REMOTE_ADDR=f"direct-peer-{uuid4().hex}",
    )
    assert independent_direct_peer.status_code == status.HTTP_400_BAD_REQUEST


def test_rotating_signed_client_identity_cannot_bypass_gateway_peer_ceiling(settings, monkeypatch):
    settings.GATEWAY_CLIENT_IDENTITY_SECRET = TEST_GATEWAY_SECRET
    monkeypatch.setitem(
        GatewayPeerSafetyThrottle.THROTTLE_RATES,
        "auth_gateway_safety",
        "3/hour",
    )
    gateway_peer = f"shared-gateway-{uuid4().hex}"

    for index in range(3):
        response = _invalid_registration(
            APIClient(),
            HTTP_X_CLARITY_CLIENT_IDENTITY=_signed_gateway_identity(uuid4().hex),
            HTTP_X_FORWARDED_FOR=f"203.0.113.{index + 1}",
            REMOTE_ADDR=gateway_peer,
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    blocked = _invalid_registration(
        APIClient(),
        HTTP_X_CLARITY_CLIENT_IDENTITY=_signed_gateway_identity(uuid4().hex),
        HTTP_X_FORWARDED_FOR="198.51.100.245",
        REMOTE_ADDR=gateway_peer,
    )
    assert blocked.status_code == status.HTTP_429_TOO_MANY_REQUESTS

    independent_gateway_peer = _invalid_registration(
        APIClient(),
        HTTP_X_CLARITY_CLIENT_IDENTITY=_signed_gateway_identity(uuid4().hex),
        HTTP_X_FORWARDED_FOR="198.51.100.245",
        REMOTE_ADDR=f"shared-gateway-{uuid4().hex}",
    )
    assert independent_gateway_peer.status_code == status.HTTP_400_BAD_REQUEST


def test_expensive_tutor_routes_share_non_forwarded_gateway_peer_ceiling(monkeypatch):
    monkeypatch.setitem(
        GatewayPeerSafetyThrottle.THROTTLE_RATES,
        "tutor_gateway_safety",
        "2/hour",
    )
    gateway_peer = f"tutor-gateway-{uuid4().hex}"

    assert GatewayPeerSafetyThrottle in AdaptLessonView.throttle_classes
    assert GatewayPeerSafetyThrottle in QuestionMessageView.throttle_classes

    def allowed(view, index: int, *, remote_addr: str = gateway_peer) -> bool:
        request = SimpleNamespace(
            META={
                "REMOTE_ADDR": remote_addr,
                "HTTP_X_FORWARDED_FOR": f"203.0.113.{index}",
                "HTTP_X_CLARITY_CLIENT_IDENTITY": _signed_gateway_identity(uuid4().hex),
            },
            user=SimpleNamespace(is_authenticated=True, pk=uuid4()),
        )
        return GatewayPeerSafetyThrottle().allow_request(request, view)

    assert allowed(AdaptLessonView(), 1)
    assert allowed(QuestionMessageView(), 2)
    assert not allowed(AdaptLessonView(), 3)
    assert allowed(
        QuestionMessageView(),
        3,
        remote_addr=f"tutor-gateway-{uuid4().hex}",
    )
