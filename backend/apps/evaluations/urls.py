from django.urls import path

from apps.evaluations.views import EvalTokenView

urlpatterns = [
    path("token", EvalTokenView.as_view(), name="eval-token"),
]
