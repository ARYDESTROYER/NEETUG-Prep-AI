from types import SimpleNamespace
from uuid import uuid4

from assessments.models import QuestionMessage
from tutor.models import TutorRun, TutorRunStatus
from tutor.serializers import QuestionMessageLifecycleSerializer


class _MessageWithoutRun:
    def __init__(self, *, status, reply=None, missing_reply=False):
        self.role = QuestionMessage.Role.LEARNER
        self.status = status
        self.citations = []
        self._reply = reply
        self._missing_reply = missing_reply

    @property
    def tutor_run(self):
        raise TutorRun.DoesNotExist

    @property
    def reply(self):
        if self._missing_reply:
            raise QuestionMessage.DoesNotExist
        return self._reply


def test_lifecycle_projection_uses_terminal_run_as_authoritative_processing_state():
    run = SimpleNamespace(id=uuid4(), status=TutorRunStatus.REVIEW_REQUIRED)
    message = SimpleNamespace(
        role=QuestionMessage.Role.LEARNER,
        status=QuestionMessage.Status.PENDING,
        tutor_run=run,
        citations=[
            {
                "title": "Reviewed rationale",
                "url": "https://example.test/rationale",
                "support": "Supports the approved answer key.",
                "source_id": str(uuid4()),
            }
        ],
    )
    serializer = QuestionMessageLifecycleSerializer()

    assert serializer.get_processing_status(message) == TutorRunStatus.REVIEW_REQUIRED
    assert serializer.get_tutor_run_id(message) == str(run.id)
    assert serializer.get_tutor_run_status(message) == TutorRunStatus.REVIEW_REQUIRED
    assert serializer.get_citations(message) == [
        {
            "title": "Reviewed rationale",
            "url": "https://example.test/rationale",
            "support": "Supports the approved answer key.",
        }
    ]


def test_lifecycle_projection_distinguishes_failed_replied_and_queued_messages_without_runs():
    serializer = QuestionMessageLifecycleSerializer()
    failed = _MessageWithoutRun(status=QuestionMessage.Status.FAILED)
    replied = _MessageWithoutRun(
        status=QuestionMessage.Status.PENDING,
        reply=SimpleNamespace(pk=uuid4()),
    )
    legacy_queued = _MessageWithoutRun(
        status=QuestionMessage.Status.COMPLETED,
        missing_reply=True,
    )

    assert serializer.get_processing_status(failed) == QuestionMessage.Status.FAILED
    assert serializer.get_tutor_run_id(failed) is None
    assert serializer.get_tutor_run_status(failed) is None
    assert serializer.get_processing_status(replied) == QuestionMessage.Status.COMPLETED
    assert serializer.get_processing_status(legacy_queued) == QuestionMessage.Status.PENDING


def test_assistant_lifecycle_projection_returns_persisted_status_without_tutor_lookup():
    serializer = QuestionMessageLifecycleSerializer()
    assistant = SimpleNamespace(
        role=QuestionMessage.Role.ASSISTANT,
        status=QuestionMessage.Status.COMPLETED,
    )

    assert serializer.get_processing_status(assistant) == QuestionMessage.Status.COMPLETED
