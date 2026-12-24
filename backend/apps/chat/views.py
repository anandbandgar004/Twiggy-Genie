"""Genie AI chat REST API views."""

from django.conf import settings
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from agent.conversation import get_or_create_conversation, list_user_conversations
from agent.genie import GenieAgent
from agent.tool_executor import DirectServiceToolExecutor, MCPToolExecutor
from core.authentication.drf_auth import BearerJWTAuthentication
from core.exceptions.errors import ValidationError


def _extract_bearer_token(request) -> str:
    auth_header = request.META.get("HTTP_AUTHORIZATION", "")
    parts = auth_header.strip().split()
    if len(parts) == 2 and parts[0].lower() == "bearer":
        return parts[1]
    return ""


class ChatView(APIView):
    authentication_classes = [BearerJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        convs = list_user_conversations(request.user.id)
        return Response({"conversations": convs}, status=200)

    def post(self, request):
        message = str(request.data.get("message", "")).strip()
        if not message:
            raise ValidationError("message is required.")
        conversation_id = request.data.get("conversation_id")

        if getattr(settings, "GENIE_USE_MCP", True):
            token = _extract_bearer_token(request)
            executor = MCPToolExecutor(bearer_token=token)
        else:
            executor = DirectServiceToolExecutor()

        agent = GenieAgent(tool_executor=executor)
        result = agent.handle_message(
            user_id=request.user.id,
            message=message,
            conversation_id=conversation_id,
        )
        return Response(result, status=200)


class ChatDetailView(APIView):
    authentication_classes = [BearerJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, conversation_id: str):
        conv = get_or_create_conversation(request.user.id, conversation_id=conversation_id)
        return Response({"conversation": conv}, status=200)
