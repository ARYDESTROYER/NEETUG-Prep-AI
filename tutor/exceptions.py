TUTOR_CONTENT_UNAVAILABLE_MESSAGE = "Tutor content is no longer available."
TUTOR_CONTENT_NOT_READY_MESSAGE = (
    "This lesson is blocked until a reviewed learning resource is published."
)
TUTOR_ACTIVITY_NOT_DUE_MESSAGE = "This lesson is not scheduled for today yet."


class TutorContentUnavailable(Exception):
    """Raised when reviewed learning content has been explicitly withdrawn."""

    def __init__(self) -> None:
        super().__init__(TUTOR_CONTENT_UNAVAILABLE_MESSAGE)


class TutorContentNotReady(Exception):
    """Raised when no reviewed learning resource is attached to a lesson."""

    def __init__(self) -> None:
        super().__init__(TUTOR_CONTENT_NOT_READY_MESSAGE)


class TutorActivityNotDue(Exception):
    """Raised when a pending lesson is requested before its scheduled day."""

    def __init__(self) -> None:
        super().__init__(TUTOR_ACTIVITY_NOT_DUE_MESSAGE)
