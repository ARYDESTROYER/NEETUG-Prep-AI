from django.urls import path

from curriculum.views import CurrentExamCycleView, ExamCycleBlueprintView, ExamCycleDetailView

app_name = "curriculum"

urlpatterns = [
    path("exam-cycles/current/", CurrentExamCycleView.as_view(), name="current-exam-cycle"),
    path("exam-cycles/<slug:code>/blueprint/", ExamCycleBlueprintView.as_view(), name="blueprint"),
    path("exam-cycles/<slug:code>/", ExamCycleDetailView.as_view(), name="exam-cycle-detail"),
]
