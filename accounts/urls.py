from django.urls import path

from accounts.views import (
    AITutorConsentView,
    AnonymousLearnerView,
    ClaimView,
    DeleteMeView,
    LoginView,
    LogoutView,
    MeView,
    RegisterView,
)

app_name = "accounts"

urlpatterns = [
    path("anonymous/", AnonymousLearnerView.as_view(), name="anonymous"),
    path("register/", RegisterView.as_view(), name="register"),
    path("login/", LoginView.as_view(), name="login"),
    path("claim/", ClaimView.as_view(), name="claim"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("me/", MeView.as_view(), name="me"),
    path("me/delete/", DeleteMeView.as_view(), name="delete-me"),
    path("me/ai-tutor-consent/", AITutorConsentView.as_view(), name="ai-tutor-consent"),
]
