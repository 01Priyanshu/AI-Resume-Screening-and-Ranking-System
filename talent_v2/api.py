"""TalentLens V2 synthetic recruitment analytics API."""

import json
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

from talent_v2.skill_extractor import (
    extract_skills,
    find_skills,
)
from talent_v2.taxonomy import JOB_ROLES
from talent_v2.warehouse import (
    DEFAULT_WAREHOUSE,
    TalentWarehouse,
)

DEFAULT_REPORT_DIR = Path(
    "reports/talent_v2"
)

REPORTS = {
    "dataset": "dataset_100000.json",
    "extraction": "extraction_benchmark.json",
    "ranking": "ranking_benchmark.json",
    "optimization": "optimization_benchmark.json",
    "responsible_ai": (
        "responsible_ai_evaluation.json"
    ),
    "warehouse": "warehouse_benchmark.json",
}


class SearchRequest(BaseModel):
    query: str = Field(
        min_length=1,
        max_length=500,
    )

    limit: int = Field(
        default=10,
        ge=1,
        le=50,
    )


def create_app(
    warehouse_path: Path = DEFAULT_WAREHOUSE,
    report_dir: Path = DEFAULT_REPORT_DIR,
):
    warehouse = TalentWarehouse(
        warehouse_path
    )

    report_dir = Path(report_dir)

    app = FastAPI(
        title="TalentLens Intelligence API",
        version="2.0.0",
        description=(
            "Synthetic profile retrieval, "
            "technical skill analytics and "
            "information retrieval evaluation. "
            "Not for real hiring decisions."
        ),
    )

    def require_warehouse():
        if not warehouse.path.is_file():
            raise HTTPException(
                status_code=503,
                detail="Warehouse unavailable.",
            )

    @app.get("/")
    def root():
        return {
            "name": "TalentLens",
            "version": "2.0.0",
            "developer": "Priyanshu Patra",
            "documentation": "/docs",
            "dataset_type": "Synthetic",
            "intended_use": "Retrieval demonstration",
        }

    @app.get("/api/health")
    def health():
        available = (
            warehouse.path.is_file()
        )

        return {
            "status": (
                "ready"
                if available
                else "unavailable"
            ),
            "warehouse_available": available,
            "reports": {
                name: (
                    report_dir / filename
                ).is_file()
                for name, filename in REPORTS.items()
            },
        }

    @app.get("/api/overview")
    def overview():
        require_warehouse()
        return warehouse.overview()

    @app.get("/api/roles")
    def roles():
        require_warehouse()
        return warehouse.roles()

    @app.get("/api/scenarios")
    def scenarios():
        require_warehouse()
        return warehouse.scenarios()

    @app.get("/api/skills")
    def skills():
        require_warehouse()
        return warehouse.skills()

    @app.get("/api/job-families")
    def job_families():
        return [
            {
                "role": role,
                "reference_skills": list(
                    skills
                ),
            }
            for role, skills in JOB_ROLES.items()
        ]

    @app.get("/api/profiles")
    def profiles(
        limit: int = Query(
            default=20,
            ge=1,
            le=100,
        ),
        offset: int = Query(
            default=0,
            ge=0,
            le=100_000,
        ),
    ):
        require_warehouse()

        records = warehouse.query(
            """
            SELECT
                candidate_id,
                actual_role,
                scenario,
                demonstrated_skills
            FROM profiles
            ORDER BY candidate_id
            LIMIT ? OFFSET ?
            """,
            [limit, offset],
        )

        return {
            "records": records,
            "limit": limit,
            "offset": offset,
        }

    @app.get("/api/profiles/{candidate_id}")
    def profile(candidate_id: str):
        require_warehouse()

        result = warehouse.profile(
            candidate_id
        )

        if result is None:
            raise HTTPException(
                status_code=404,
                detail="Synthetic profile not found.",
            )

        return {
            **result,
            "extraction": extract_skills(
                result["text"]
            ),
            "dataset_type": "Synthetic",
        }

    @app.post("/api/search")
    def search(request: SearchRequest):
        require_warehouse()

        required = sorted(
            find_skills(request.query)
        )

        if not required:
            raise HTTPException(
                status_code=422,
                detail=(
                    "No supported technical "
                    "skills found in the query."
                ),
            )

        results = warehouse.search(
            required,
            request.limit,
        )

        for result in results:
            result["missing_reference_skills"] = (
                sorted(
                    set(required)
                    - set(result["matched_skills"])
                )
            )

        return {
            "query": request.query,
            "reference_skills": required,
            "method": "SQL evidence coverage",
            "results": results,
            "dataset_type": "Synthetic",
            "notice": (
                "Evidence coverage measures "
                "technical skill overlap. "
                "It is not a hiring recommendation."
            ),
        }

    @app.get("/api/reports/{name}")
    def reports(name: str):
        filename = REPORTS.get(name)

        if filename is None:
            raise HTTPException(
                status_code=404,
                detail="Unknown report.",
            )

        path = report_dir / filename

        if not path.is_file():
            raise HTTPException(
                status_code=404,
                detail="Report unavailable.",
            )

        return json.loads(
            path.read_text(
                encoding="utf-8"
            )
        )

    return app


app = create_app()