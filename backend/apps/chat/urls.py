from django.urls import path

from apps.chat.views import ChatDetailView, ChatView

urlpatterns = [
    path("", ChatView.as_view(), name="chat-list-create"),
    path("<str:conversation_id>/", ChatDetailView.as_view(), name="chat-detail"),
]
