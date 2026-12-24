"""Cart API views."""

from core.authentication.drf_auth import BearerJWTAuthentication
from core.services.cart_service import (
    add_to_cart,
    clear_cart,
    get_cart,
    remove_cart_item,
    update_cart_item,
)
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView


class CartView(APIView):
    authentication_classes = [BearerJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({"cart": get_cart(request.user.id)}, status=200)

    def delete(self, request):
        return Response({"cart": clear_cart(request.user.id)}, status=200)


class CartItemsView(APIView):
    authentication_classes = [BearerJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        cart = add_to_cart(
            user_id=request.user.id,
            dish_id=request.data.get("dish_id", ""),
            quantity=request.data.get("quantity", 1),
            replace_restaurant=bool(request.data.get("replace_restaurant", False)),
        )
        return Response({"cart": cart}, status=200)


class CartItemDetailView(APIView):
    authentication_classes = [BearerJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def patch(self, request, dish_id: str):
        cart = update_cart_item(
            user_id=request.user.id,
            dish_id=dish_id,
            quantity=request.data.get("quantity"),
        )
        return Response({"cart": cart}, status=200)

    def delete(self, request, dish_id: str):
        cart = remove_cart_item(user_id=request.user.id, dish_id=dish_id)
        return Response({"cart": cart}, status=200)
