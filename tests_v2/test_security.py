import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

from talent_v2.load_benchmark import (
    latency_summary,
    validate_response,
)
from talent_v2.security import (
    ResourceControlMiddleware,
)
from talent_v2.server import create_protected_app


@pytest.fixture
def client():
    app = FastAPI()

    app.add_middleware(
        ResourceControlMiddleware,
        max_concurrency=4,
        max_body_bytes=128,
    )

    @app.get("/")
    def root():
        return {"status": "ready"}

    @app.post("/echo")
    async def echo(request: Request):
        return await request.json()

    return TestClient(app)


def test_normal_request(client):
    assert client.get("/").status_code == 200


def test_request_id(client):
    response = client.get("/")

    assert response.headers.get(
        "X-Request-ID"
    )


def test_unique_request_ids(client):
    first = client.get("/").headers[
        "X-Request-ID"
    ]

    second = client.get("/").headers[
        "X-Request-ID"
    ]

    assert first != second


def test_content_security_headers(client):
    response = client.get("/")

    assert (
        response.headers[
            "X-Content-Type-Options"
        ]
        == "nosniff"
    )

    assert (
        response.headers["X-Frame-Options"]
        == "DENY"
    )


def test_small_request_body(client):
    response = client.post(
        "/echo",
        json={"text": "Python and SQL"},
    )

    assert response.status_code == 200

    assert response.json() == {
        "text": "Python and SQL"
    }


def test_large_request_rejected(client):
    response = client.post(
        "/echo",
        json={"text": "x" * 1000},
    )

    assert response.status_code == 413


def test_chunked_request_rejected(client):
    def chunks():
        yield b"x" * 80
        yield b"x" * 80

    response = client.post(
        "/echo",
        content=chunks(),
    )

    assert response.status_code == 413


def test_request_after_rejection(client):
    client.post(
        "/echo",
        json={"text": "x" * 1000},
    )

    assert client.get("/").status_code == 200


def test_untrusted_host(tmp_path):
    app = create_protected_app(
        tmp_path / "missing.duckdb",
        tmp_path,
    )

    response = TestClient(app).get(
        "/",
        headers={"Host": "untrusted.example"},
    )

    assert response.status_code == 400


def test_empty_latency_summary():
    assert latency_summary([]) == {}


def test_latency_metrics():
    result = latency_summary(
        [10, 20, 30]
    )

    assert result["median_ms"] == 20

    assert result["maximum_ms"] == 30


def test_overview_validation():
    assert validate_response(
        "/api/overview",
        {"total_profiles": 100_000},
    )


def test_invalid_response_payload():
    assert not validate_response(
        "/api/overview",
        {"total_profiles": 10},
    )