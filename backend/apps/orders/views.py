"""Order preview, placement, listing, tracking, and cancellation API views."""

from core.authentication.drf_auth import BearerJWTAuthentication
from core.services.order_service import (
    cancel_order,
    list_orders,
    place_order,
    preview_order,
    track_order,
)
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView


class OrderPreviewView(APIView):
    authentication_classes = [BearerJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        req_budget = request.data.get("budget")
        ignore_default = bool(request.data.get("ignore_default_budget", False))
        preview = preview_order(
            user_id=request.user.id,
            request_budget=float(req_budget) if req_budget is not None else None,
            ignore_default_budget=ignore_default,
        )
        return Response({"preview": preview}, status=200)


class OrderListCreateView(APIView):
    authentication_classes = [BearerJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        orders = list_orders(request.user.id)
        return Response({"orders": orders}, status=200)

    def post(self, request):
        order = place_order(
            user_id=request.user.id,
            confirmation_id=request.data.get("confirmation_id", ""),
            reconfirmed_above_2000=bool(request.data.get("reconfirmed_above_2000", False)),
        )
        return Response({"order": order}, status=201)


class OrderDetailView(APIView):
    authentication_classes = [BearerJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, order_id: str):
        order = track_order(request.user.id, order_id)
        return Response({"order": order}, status=200)


class OrderCancelView(APIView):
    authentication_classes = [BearerJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request, order_id: str):
        order = cancel_order(request.user.id, order_id)
        return Response({"order": order}, status=200)
