from django.urls import path

from common.views import HealthView, ReadinessView, StartupView

urlpatterns = [
    path("", HealthView.as_view(), name="health"),
    path("startup/", StartupView.as_view(), name="startup"),
    path("ready/", ReadinessView.as_view(), name="readiness"),
]
