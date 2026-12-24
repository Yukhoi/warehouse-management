"""Anonymous CSRF initialization; no credential authentication or domain writes."""

from django.middleware.csrf import get_token
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from drf_spectacular.utils import extend_schema
from rest_framework.exceptions import MethodNotAllowed, NotAcceptable
from rest_framework.permissions import AllowAny
from rest_framework.renderers import JSONRenderer
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.users.serializers import CSRFErrorSerializer, CSRFResponseSerializer


@method_decorator(never_cache, name="dispatch")
class CSRFView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    renderer_classes = [JSONRenderer]

    def handle_exception(self, exc):
        response = super().handle_exception(exc)
        if isinstance(exc, (MethodNotAllowed, NotAcceptable)):
            response.data["code"] = exc.get_codes()
        return response

    @extend_schema(
        auth=[], responses={200: CSRFResponseSerializer, 406: CSRFErrorSerializer}
    )
    def get(self, request):
        return Response({"csrf_token": get_token(request._request)})
