from __future__ import annotations

from typing import Any

from django.http import JsonResponse

from accounts.throttling import gateway_identity_header_is_valid_or_absent


class GatewayIdentityValidationMiddleware:
    """Fail closed when a gateway claims an identity with the wrong signing secret."""

    def __init__(self, get_response: Any) -> None:
        self.get_response = get_response

    def __call__(self, request: Any) -> Any:
        if not gateway_identity_header_is_valid_or_absent(request):
            response = JsonResponse(
                {"detail": "The gateway identity configuration could not be verified."},
                status=503,
            )
            response["Cache-Control"] = "no-store"
            return response
        return self.get_response(request)
