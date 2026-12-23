from pathlib import Path

from django.http import HttpResponse
from django.urls import path

from config.urls import urlpatterns as production_patterns


def harness(request):
    return HttpResponse(
        (Path(__file__).parent / "fixtures" / "auth_test.html").read_text()
    )


urlpatterns = [*production_patterns, path("__test__/foundation/", harness)]
