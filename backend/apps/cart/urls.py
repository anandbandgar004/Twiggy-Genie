from django.urls import path

from apps.cart.views import CartItemDetailView, CartItemsView, CartView

urlpatterns = [
    path("", CartView.as_view(), name="cart-detail"),
    path("items/", CartItemsView.as_view(), name="cart-items"),
    path("items/<str:dish_id>/", CartItemDetailView.as_view(), name="cart-item-detail"),
]
