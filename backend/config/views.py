from django.db import DatabaseError, connection
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


@api_view(["GET"])
@permission_classes([AllowAny])
def health_check(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")

        return Response(
            {
                "status": "UP",
                "database": "UP",
            }
        )

    except DatabaseError:
        return Response(
            {
                "status": "DOWN",
                "database": "DOWN",
            },
            status=503,
        )
