from django.urls import path

from tutor.views import (
    AdaptLessonView,
    QuestionMessageListView,
    QuestionThreadDetailView,
    QuestionThreadListView,
    TutorFeedbackView,
)

urlpatterns = [
    path(
        "tutor/plan-activities/<uuid:activity_id>/adapt-lesson/",
        AdaptLessonView.as_view(),
        name="adapt-lesson",
    ),
    path("tutor/runs/<uuid:run_id>/feedback/", TutorFeedbackView.as_view(), name="tutor-feedback"),
    path(
        "tutor/question-threads/",
        QuestionThreadListView.as_view(),
        name="tutor-question-thread-list",
    ),
    path(
        "tutor/question-threads/<uuid:thread_id>/",
        QuestionThreadDetailView.as_view(),
        name="tutor-question-thread-detail",
    ),
    path(
        "tutor/question-threads/<uuid:thread_id>/messages/",
        QuestionMessageListView.as_view(),
        name="tutor-question-message-list",
    ),
]
