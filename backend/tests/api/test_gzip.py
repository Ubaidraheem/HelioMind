"""Content negotiation compresses transport bytes without changing any result."""

from fastapi.testclient import TestClient

from tests.api.helpers import preset_request


def test_gzip_negotiation_preserves_the_complete_comparison(client: TestClient) -> None:
    # Prime the snapshot so both encodings contain identical original timings/provenance.
    assert client.post("/api/compare", json=preset_request()).status_code == 200
    plain = client.post(
        "/api/compare", json=preset_request(), headers={"Accept-Encoding": "identity"}
    )
    zipped = client.post("/api/compare", json=preset_request(), headers={"Accept-Encoding": "gzip"})
    assert plain.status_code == zipped.status_code == 200
    assert "content-encoding" not in plain.headers
    assert zipped.headers["content-encoding"] == "gzip"
    assert "Accept-Encoding" in zipped.headers["vary"]
    assert zipped.content == plain.content  # TestClient decodes gzip, including all plan fields.
    assert zipped.json() == plain.json()
    if "content-length" in zipped.headers:
        assert int(zipped.headers["content-length"]) < len(plain.content)


def test_small_health_response_stays_uncompressed(client: TestClient) -> None:
    response = client.get("/api/health", headers={"Accept-Encoding": "gzip"})
    assert response.status_code == 200 and len(response.content) < 1024
    assert "content-encoding" not in response.headers
