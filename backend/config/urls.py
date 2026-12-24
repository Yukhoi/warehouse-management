from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView,
)

from config.views import health_check

urlpatterns = [
    path("api/v1/auth/", include("apps.users.urls")),
    path("admin/", admin.site.urls),
    path(
        "api/v1/health/",
        health_check,
        name="health",
    ),
    path(
        "api/v1/schema/",
        SpectacularAPIView.as_view(),
        name="schema",
    ),
    path(
        "api/v1/docs/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui",
    ),
]
