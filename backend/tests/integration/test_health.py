import pytest
from rest_framework.test import APIClient


@pytest.mark.django_db
def test_health_check_returns_up():
    client = APIClient()

    response = client.get("/api/v1/health/")

    assert response.status_code == 200
    assert response.json() == {
        "status": "UP",
        "database": "UP",
    }
