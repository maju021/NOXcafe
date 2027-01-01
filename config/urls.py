from django.contrib import admin
from django.urls import include, path
from django.http import JsonResponse


def healthcheck(_request):
    return JsonResponse({"status": "ok", "service": "nox-cafe"})


urlpatterns = [
    path("health/", healthcheck, name="healthcheck"),
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),\n    path("", include("catalog.urls")),
]
