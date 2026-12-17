import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_health_endpoint_returns_200(client):
    response = client.get(reverse("common:health"))
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.django_db
def test_home_uses_base_template(client):
    response = client.get(reverse("common:home"))
    assert response.status_code == 200
    assert b"Library Management System" in response.content
