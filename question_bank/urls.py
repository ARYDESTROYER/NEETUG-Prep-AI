from django.urls import path

from question_bank.views import (
    EditorialAdjudicationView,
    QuestionBankStatsView,
    QuestionBankValidationView,
)

app_name = "question_bank"

urlpatterns = [
    path("staff/question-bank/stats/", QuestionBankStatsView.as_view(), name="stats"),
    path(
        "staff/question-bank/validation/",
        QuestionBankValidationView.as_view(),
        name="validation",
    ),
    path(
        "staff/editorial-reports/<uuid:entry_id>/adjudicate/",
        EditorialAdjudicationView.as_view(),
        name="editorial-adjudicate",
    ),
]
