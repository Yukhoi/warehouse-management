from pathlib import Path

from django.http import HttpResponse, JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_POST

from config.urls import urlpatterns as production_patterns


def harness(request):
    return HttpResponse(
        (Path(__file__).parent / "fixtures" / "auth_test.html").read_text()
    )


@csrf_protect
@require_POST
def csrf_probe(request):
    return JsonResponse({"ok": True})


urlpatterns = [
    *production_patterns,
    path("__test__/foundation/", harness),
    path("__test__/csrf-probe/", csrf_probe),
]
