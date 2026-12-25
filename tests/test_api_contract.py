from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_health_endpoint_is_public():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_employee_management_requires_authentication():
    response = client.get("/api/v1/employees")
    assert response.status_code == 401


def test_versioned_attendance_routes_are_documented():
    paths = app.openapi()["paths"]
    assert "/api/v1/attendance/me" in paths
    assert "/api/v1/attendance/check-in" in paths
    assert "/api/v1/attendance/check-out" in paths
