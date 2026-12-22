"""Protected TalentLens application server."""

from pathlib import Path

from starlette.middleware.trustedhost import (
    TrustedHostMiddleware,
)

from talent_v2.api import create_app
from talent_v2.security import (
    ResourceControlMiddleware,
)


def create_protected_app(
    warehouse_path=Path(
        "data/talent_v2/warehouse.duckdb"
    ),
    report_dir=Path(
        "reports/talent_v2"
    ),
    max_concurrency=32,
):
    app = create_app(
        warehouse_path,
        report_dir,
    )

    app.add_middleware(
        ResourceControlMiddleware,
        max_concurrency=max_concurrency,
        max_body_bytes=16_384,
        queue_timeout=10.0,
        body_timeout=5.0,
    )

    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=[
            "localhost",
            "127.0.0.1",
            "testserver",
        ],
    )

    return app


app = create_protected_app()