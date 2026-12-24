from django.urls import path

from apps.users.views import CSRFView

urlpatterns = [path("csrf/", CSRFView.as_view(), name="csrf")]
