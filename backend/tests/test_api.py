
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_root_endpoint():

    response = client.get("/")

    assert response.status_code == 200

    data = response.json()

    assert data["message"] == (
        "Welcome to the GridironIQ API"
    )

    assert data["documentation"] == "/docs"
    assert data["health"] == "/health"
    assert data["api_info"] == "/api/v1/info"


def test_health_endpoint():

    response = client.get("/health")

    assert response.status_code == 200

    assert response.json() == {
        "status": "ok",
        "service": "GridironIQ"
    }


def test_application_info_endpoint():

    response = client.get("/api/v1/info")

    assert response.status_code == 200

    data = response.json()

    assert data["name"] == "GridironIQ"
    assert data["version"] == "0.1.0"
    assert data["api_version"] == "v1"


def test_supported_positions():

    response = client.get("/api/v1/info")

    assert response.status_code == 200

    assert response.json()["supported_positions"] == [
        "QB",
        "RB",
        "WR",
        "TE"
    ]


def test_supported_scoring_formats():

    response = client.get("/api/v1/info")

    assert response.status_code == 200

    assert response.json()["supported_scoring_formats"] == [
        "standard",
        "half_ppr",
        "full_ppr"
    ]


def test_invalid_endpoint():

    response = client.get("/invalid-endpoint")

    assert response.status_code == 404


def test_unsupported_http_method():

    response = client.post("/health")

    assert response.status_code == 405


def test_swagger_documentation():

    response = client.get("/docs")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]


def test_openapi_schema():

    response = client.get("/openapi.json")

    assert response.status_code == 200

    schema = response.json()

    assert schema["info"]["title"] == "GridironIQ API"

    assert "/" in schema["paths"]
    assert "/health" in schema["paths"]
    assert "/api/v1/info" in schema["paths"]


def test_json_response_content_type():

    response = client.get("/health")

    assert "application/json" in (
        response.headers["content-type"]
    )