class AssessmentError(Exception):
    """Base class for expected assessment-domain failures."""


class FormAssemblyError(AssessmentError):
    pass


class InvalidAttemptState(AssessmentError):
    pass


class SectionLocked(AssessmentError):
    pass


class AssessmentBoundaryError(AssessmentError):
    pass


class IdempotencyConflict(AssessmentError):
    pass


class AssessmentNotFound(AssessmentError):
    pass
