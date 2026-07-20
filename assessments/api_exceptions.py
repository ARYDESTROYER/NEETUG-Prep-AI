from __future__ import annotations

from typing import Any, cast

from rest_framework import status
from rest_framework.exceptions import APIException

from assessments.exceptions import (
    ASSESSMENT_REVIEW_UNAVAILABLE_MESSAGE,
    AssessmentCreationLimited,
)


class AssessmentCreationLimitedAPI(APIException):
    status_code = status.HTTP_429_TOO_MANY_REQUESTS
    default_code = "assessment_creation_limited"

    def __init__(self, exc: AssessmentCreationLimited) -> None:
        self.default_code = exc.code
        self.wait = exc.retry_after_seconds
        recovery = {
            "code": exc.code,
            "retry_after_seconds": exc.retry_after_seconds,
            "retry_at": exc.retry_at.isoformat() if exc.retry_at is not None else None,
            "limit": exc.limit,
            "attempts_used": exc.attempts_used,
            "latest_completed_attempt_id": (
                str(exc.latest_completed_attempt_id)
                if exc.latest_completed_attempt_id is not None
                else None
            ),
        }
        super().__init__(
            detail={
                "detail": str(exc),
                "retry_after_seconds": exc.retry_after_seconds,
                "assessment_limit": recovery,
            },
            code=exc.code,
        )
        # APIException coerces every primitive detail value to ErrorDetail text.
        # Keep the machine-readable retry bound numeric in the public envelope.
        detail = cast(dict[str, Any], self.detail)
        detail["retry_after_seconds"] = exc.retry_after_seconds
        detail["assessment_limit"] = recovery


class AssessmentReviewUnavailableAPI(APIException):
    """Public, content-free response for withdrawn historical question material."""

    status_code = status.HTTP_409_CONFLICT
    default_detail = ASSESSMENT_REVIEW_UNAVAILABLE_MESSAGE
    default_code = "assessment_review_unavailable"
