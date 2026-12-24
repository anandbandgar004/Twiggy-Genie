"""Root URL configuration for Twiggy Genie."""

from core.repositories.mongo import check_mongo_health
from django.urls import include, path
from rest_framework.decorators import api_view
from rest_framework.response import Response


@api_view(["GET"])
def health_check(request):
    """Basic health check verifying Django and MongoDB connectivity."""
    mongo_status = check_mongo_health()
    status_code = 200 if mongo_status["connected"] else 503
    return Response(
        {
            "status": "ok" if mongo_status["connected"] else "degraded",
            "service": "twiggy-genie-backend",
            "mongodb": mongo_status,
        },
        status=status_code,
    )


urlpatterns = [
    path("api/health/", health_check, name="health-check"),
    path("api/auth/", include("apps.accounts.urls")),
    path("api/eval/", include("apps.evaluations.urls")),
    path("api/restaurants/", include("apps.restaurants.urls")),
    path("api/cart/", include("apps.cart.urls")),
    path("api/orders/", include("apps.orders.urls")),
    path("api/chat/", include("apps.chat.urls")),
]
