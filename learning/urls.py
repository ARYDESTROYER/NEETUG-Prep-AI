from django.urls import path

from learning.views import (
    ActivityEventView,
    CurrentPlanView,
    ForecastView,
    MistakeNotebookView,
    MistakeRetestProvisionView,
    NextActionSkipView,
    NextActionView,
    PreparednessView,
    ProgressView,
    ProvisionNextActionView,
    StagnationOverrideView,
    StrategyDecisionsView,
    WeaknessesView,
)

urlpatterns = [
    path("me/next-action/", NextActionView.as_view(), name="next-action"),
    path(
        "me/next-action/provision/",
        ProvisionNextActionView.as_view(),
        name="next-action-provision",
    ),
    path("me/next-action/skip/", NextActionSkipView.as_view(), name="next-action-skip"),
    path("me/plan/", CurrentPlanView.as_view(), name="current-plan"),
    path("me/weaknesses/", WeaknessesView.as_view(), name="weaknesses"),
    path("me/mistake-notebook/", MistakeNotebookView.as_view(), name="mistake-notebook"),
    path(
        "me/mistake-notebook/<uuid:mistake_id>/retest/",
        MistakeRetestProvisionView.as_view(),
        name="mistake-retest-provision",
    ),
    path("me/forecast/", ForecastView.as_view(), name="forecast"),
    path("me/preparedness/", PreparednessView.as_view(), name="preparedness"),
    path("me/progress/", ProgressView.as_view(), name="progress"),
    path("me/strategy-decisions/", StrategyDecisionsView.as_view(), name="strategy-decisions"),
    path(
        "me/strategy-decisions/<uuid:decision_id>/override/",
        StagnationOverrideView.as_view(),
        name="strategy-decision-override",
    ),
    path(
        "me/plan/activities/<uuid:activity_id>/events/",
        ActivityEventView.as_view(),
        name="activity-event",
    ),
]
