"""Evaluation token API view (POST /api/eval/token)."""

from core.services.user_service import create_eval_user_and_token
from rest_framework.response import Response
from rest_framework.views import APIView


class EvalTokenView(APIView):
    def post(self, request):
        result = create_eval_user_and_token(request.data)
        return Response({"token": result["token"]}, status=201)
