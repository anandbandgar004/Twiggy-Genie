from django.urls import path

from apps.menu.views import RestaurantMenuView
from apps.restaurants.views import RestaurantSearchView

urlpatterns = [
    path("", RestaurantSearchView.as_view(), name="restaurant-search"),
    path("<str:restaurant_id>/menu/", RestaurantMenuView.as_view(), name="restaurant-menu"),
]
