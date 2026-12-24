from django.urls import path

from apps.orders.views import (
    OrderCancelView,
    OrderDetailView,
    OrderListCreateView,
    OrderPreviewView,
)

urlpatterns = [
    path("preview/", OrderPreviewView.as_view(), name="order-preview"),
    path("", OrderListCreateView.as_view(), name="order-list-create"),
    path("<str:order_id>/", OrderDetailView.as_view(), name="order-detail"),
    path("<str:order_id>/cancel/", OrderCancelView.as_view(), name="order-cancel"),
]
