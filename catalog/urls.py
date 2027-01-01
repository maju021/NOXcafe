from django.urls import path
from . import views

app_name = "catalog"
urlpatterns = [
    path("menu/<slug:cafe_slug>/<slug:branch_code>/", views.public_menu, name="public_menu"),
    path("menu/<slug:cafe_slug>/<slug:branch_code>/qr.png", views.public_menu_qr, name="public_menu_qr"),
    path("menu/<slug:cafe_slug>/order/<uuid:order_id>/", views.order_confirmation, name="order_confirmation"),
]
