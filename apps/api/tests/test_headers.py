from fastapi.testclient import TestClient


def test_api_responses_are_not_cacheable_or_sniffable(client: TestClient) -> None:
    for path in ("/api/health", "/api/departments", "/api/does-not-exist"):
        response = client.get(path)
        assert response.headers["cache-control"] == "no-store", path
        assert response.headers["x-content-type-options"] == "nosniff", path


def test_export_keeps_its_own_no_store(client: TestClient) -> None:
    assert client.get("/api/d/security/export").headers["cache-control"] == "no-store"
