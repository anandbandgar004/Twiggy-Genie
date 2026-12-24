"""Restaurant menu API view."""

from core.authentication.drf_auth import BearerJWTAuthentication
from core.services.menu_service import get_menu
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView


class RestaurantMenuView(APIView):
    authentication_classes = [BearerJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, restaurant_id: str):
        params = request.query_params
        jain_raw = params.get("jain_only")
        jain_only = None if jain_raw is None else jain_raw.lower() in ("true", "1", "yes")
        excl = params.get("exclude_allergens")
        exclude_allergens = [a.strip() for a in excl.split(",") if a.strip()] if excl else None

        result = get_menu(
            restaurant_id=restaurant_id,
            user_id=request.user.id,
            diet=params.get("diet"),
            jain_only=jain_only,
            exclude_allergens=exclude_allergens,
            max_price=float(params["max_price"]) if params.get("max_price") else None,
            max_spice=int(params["max_spice"]) if params.get("max_spice") else None,
            min_rating=float(params["min_rating"]) if params.get("min_rating") else None,
        )
        return Response(result, status=200)
