"""Restaurant search API view."""

from core.authentication.drf_auth import BearerJWTAuthentication
from core.services.restaurant_service import search_restaurants
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView


class RestaurantSearchView(APIView):
    authentication_classes = [BearerJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        params = request.query_params
        is_open_raw = params.get("is_open")
        is_open = True if is_open_raw is None else is_open_raw.lower() in ("true", "1", "yes")

        results = search_restaurants(
            user_id=request.user.id,
            city=params.get("city"),
            cuisine=params.get("cuisine"),
            min_rating=float(params["min_rating"]) if params.get("min_rating") else None,
            is_open=is_open,
            max_price_band=int(params["price_band"]) if params.get("price_band") else None,
            max_eta=int(params["max_eta"]) if params.get("max_eta") else None,
            diet=params.get("diet"),
            query_text=params.get("q"),
        )
        return Response({"restaurants": results, "count": len(results)}, status=200)
