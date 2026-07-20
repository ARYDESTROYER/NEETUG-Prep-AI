from __future__ import annotations

from datetime import datetime
from uuid import UUID

ASSESSMENT_CONTENT_UNAVAILABLE_MESSAGE = (
    "This assessment is no longer available. Abandon it and create a new assessment."
)
ASSESSMENT_REVIEW_UNAVAILABLE_MESSAGE = "Question review content is no longer available."


class AssessmentError(Exception):
    """Base class for expected assessment-domain failures."""


class FormAssemblyError(AssessmentError):
    pass


class FullMockFreshnessError(FormAssemblyError):
    """A full mock can be retried against the reviewed pool with disclosed reuse."""


class AssessmentContentUnavailable(AssessmentError):
    """Frozen in-flight content no longer belongs to the operational serving pool."""

    def __init__(self) -> None:
        super().__init__(ASSESSMENT_CONTENT_UNAVAILABLE_MESSAGE)


class AssessmentReviewUnavailable(AssessmentError):
    """Current governance no longer permits historical question-content disclosure."""

    def __init__(self) -> None:
        super().__init__(ASSESSMENT_REVIEW_UNAVAILABLE_MESSAGE)


class InvalidAttemptState(AssessmentError):
    pass


class SectionLocked(AssessmentError):
    pass


class AssessmentBoundaryError(AssessmentError):
    pass


class IdempotencyConflict(AssessmentError):
    pass


class AssessmentCreationLimited(AssessmentError):
    """A learner-scoped storage limit rejected a new assessment allocation.

    The bounded recovery metadata lets a client explain a rolling-window limit
    without guessing at a midnight reset. It never includes question content or
    another learner's data.
    """

    def __init__(
        self,
        detail: str,
        *,
        code: str,
        retry_after_seconds: int,
        retry_at: datetime | None = None,
        limit: int | None = None,
        attempts_used: int | None = None,
        latest_completed_attempt_id: UUID | None = None,
    ) -> None:
        self.code = code
        self.retry_after_seconds = max(1, retry_after_seconds)
        self.retry_at = retry_at
        self.limit = limit
        self.attempts_used = attempts_used
        self.latest_completed_attempt_id = latest_completed_attempt_id
        super().__init__(detail)


class ResponseMutationLimitReached(AssessmentError):
    """The append-only response history for one question reached its safe bound."""


class AssessmentNotFound(AssessmentError):
    pass
