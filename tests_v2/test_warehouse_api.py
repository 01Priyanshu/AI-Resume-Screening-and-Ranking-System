import pytest
from fastapi.testclient import TestClient

from talent_v2.api import create_app
from talent_v2.extraction_benchmark import benchmark
from talent_v2.synthetic_data import write_dataset
from talent_v2.warehouse import (
    TalentWarehouse,
    build_warehouse,
)


@pytest.fixture(scope="module")
def environment(tmp_path_factory):
    folder = tmp_path_factory.mktemp(
        "talent_warehouse"
    )

    data_path = folder / "profiles.jsonl"
    feature_path = folder / "features.parquet"
    db_path = folder / "warehouse.duckdb"

    write_dataset(
        100,
        42,
        data_path,
    )

    benchmark(
        data_path,
        feature_path,
    )

    report = build_warehouse(
        data_path,
        feature_path,
        db_path,
    )

    return {
        "folder": folder,
        "warehouse": TalentWarehouse(db_path),
        "report": report,
        "client": TestClient(
            create_app(db_path, folder)
        ),
    }


def test_warehouse_ingestion(environment):
    report = environment["report"]

    assert report["warehouse_profiles"] == 100

    assert report[
        "identifier_reconciliation"
    ]


def test_warehouse_roles(environment):
    roles = environment["warehouse"].roles()

    assert len(roles) == 8

    assert sum(
        row["profiles"]
        for row in roles
    ) == 100


def test_warehouse_overview(environment):
    result = environment[
        "warehouse"
    ].overview()

    assert result["total_profiles"] == 100


def test_warehouse_search(environment):
    rows = environment[
        "warehouse"
    ].search(["Python", "SQL"], 10)

    assert len(rows) <= 10

    assert all(
        row["match_count"] > 0
        for row in rows
    )


def test_warehouse_empty_search(environment):
    assert environment[
        "warehouse"
    ].search([]) == []


def test_api_root(environment):
    result = environment["client"].get("/")

    assert result.status_code == 200
    assert result.json()["name"] == "TalentLens"


def test_api_health(environment):
    result = environment[
        "client"
    ].get("/api/health")

    assert result.json()["status"] == "ready"


def test_api_overview(environment):
    result = environment[
        "client"
    ].get("/api/overview")

    assert result.status_code == 200

    assert result.json()[
        "total_profiles"
    ] == 100


@pytest.mark.parametrize(
    "endpoint",
    [
        "/api/roles",
        "/api/scenarios",
        "/api/skills",
        "/api/job-families",
    ],
)
def test_analytics_endpoints(
    environment,
    endpoint,
):
    result = environment[
        "client"
    ].get(endpoint)

    assert result.status_code == 200
    assert result.json()


def test_api_pagination(environment):
    result = environment[
        "client"
    ].get("/api/profiles?limit=5")

    assert len(
        result.json()["records"]
    ) == 5


def test_api_invalid_pagination(environment):
    result = environment[
        "client"
    ].get("/api/profiles?limit=1000")

    assert result.status_code == 422


def test_profile_evidence(environment):
    result = environment[
        "client"
    ].get("/api/profiles/CAND-0000001")

    assert result.status_code == 200
    assert "extraction" in result.json()


def test_unknown_profile(environment):
    result = environment[
        "client"
    ].get("/api/profiles/unknown")

    assert result.status_code == 404


def test_search_endpoint(environment):
    result = environment[
        "client"
    ].post(
        "/api/search",
        json={
            "query": "Python SQL Pandas",
            "limit": 10,
        },
    )

    assert result.status_code == 200

    assert "reference_skills" in result.json()

    assert result.json()["results"]


def test_unknown_skill(environment):
    result = environment[
        "client"
    ].post(
        "/api/search",
        json={
            "query": "notarecognizedskill",
        },
    )

    assert result.status_code == 422


def test_unknown_report(environment):
    result = environment[
        "client"
    ].get("/api/reports/unknown")

    assert result.status_code == 404


def test_unavailable_warehouse(tmp_path):
    client = TestClient(
        create_app(
            tmp_path / "missing.duckdb",
            tmp_path,
        )
    )

    result = client.get("/api/overview")

    assert result.status_code == 503