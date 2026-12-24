"""Public CSRF bootstrap response schema."""

from rest_framework import serializers


class CSRFResponseSerializer(serializers.Serializer):
    csrf_token = serializers.CharField()


class CSRFErrorSerializer(serializers.Serializer):
    code = serializers.CharField()
    detail = serializers.CharField()
