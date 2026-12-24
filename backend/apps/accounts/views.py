"""Account registration, login, and profile API views."""

from core.authentication.drf_auth import BearerJWTAuthentication
from core.services.user_service import (
    get_profile,
    login_user,
    register_user,
    update_profile,
)
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView


class RegisterView(APIView):
    def post(self, request):
        result = register_user(request.data)
        return Response(result, status=201)


class LoginView(APIView):
    def post(self, request):
        result = login_user(
            email=request.data.get("email", ""),
            password=request.data.get("password", ""),
        )
        return Response(result, status=200)


class ProfileView(APIView):
    authentication_classes = [BearerJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({"user": get_profile(request.user.id)}, status=200)

    def patch(self, request):
        updated = update_profile(request.user.id, request.data)
        return Response({"user": updated}, status=200)
