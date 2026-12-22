"""Local concurrent analytical API benchmark."""

import argparse
import asyncio
import json
import statistics
import time
from collections import Counter
from pathlib import Path

import httpx
import numpy as np

WORKLOADS = (
    ("GET", "/api/overview", None),
    ("GET", "/api/roles", None),
    ("GET", "/api/scenarios", None),
    ("GET", "/api/skills", None),
    ("GET", "/api/profiles?limit=20", None),
    ("GET", "/api/profiles/CAND-0000001", None),
    ("GET", "/api/reports/ranking", None),
    (
        "POST",
        "/api/search",
        {
            "query": "Python SQL Pandas statistics",
            "limit": 10,
        },
    ),
)


def validate_response(
    endpoint,
    payload,
):
    """Check basic application-level response content."""

    if endpoint == "/api/overview":
        return (
            isinstance(payload, dict)
            and payload.get("total_profiles") == 100_000
        )

    if endpoint in {
        "/api/roles",
        "/api/scenarios",
        "/api/skills",
    }:
        return (
            isinstance(payload, list)
            and len(payload) > 0
        )

    if endpoint == "/api/search":
        return (
            isinstance(payload, dict)
            and isinstance(
                payload.get("results"),
                list,
            )
            and len(payload["results"]) == 10
            and payload.get("dataset_type")
            == "Synthetic"
        )

    if endpoint.startswith(
        "/api/profiles?"
    ):
        return (
            isinstance(payload, dict)
            and len(
                payload.get("records", [])
            ) == 20
        )

    if endpoint.startswith(
        "/api/profiles/"
    ):
        return (
            isinstance(payload, dict)
            and payload.get("candidate_id")
            == "CAND-0000001"
            and "extraction" in payload
        )

    if endpoint == "/api/reports/ranking":
        return (
            isinstance(payload, dict)
            and "results" in payload
        )

    return False


def latency_summary(values):
    if not values:
        return {}

    return {
        "mean_ms": round(
            statistics.mean(values),
            3,
        ),
        "median_ms": round(
            statistics.median(values),
            3,
        ),
        "p95_ms": round(
            float(np.percentile(values, 95)),
            3,
        ),
        "p99_ms": round(
            float(np.percentile(values, 99)),
            3,
        ),
        "maximum_ms": round(
            max(values),
            3,
        ),
    }


async def worker(
    client,
    worker_id,
    iterations,
):
    records = []

    for index in range(iterations):
        workload = WORKLOADS[
            (worker_id + index)
            % len(WORKLOADS)
        ]

        method, endpoint, body = workload

        started = time.perf_counter()

        status = "error"
        successful = False

        try:
            response = await client.request(
                method,
                endpoint,
                json=body,
            )

            status = str(
                response.status_code
            )

            if response.status_code == 200:
                successful = validate_response(
                    endpoint,
                    response.json(),
                )

        except (
            httpx.HTTPError,
            ValueError,
        ):
            successful = False

        latency = (
            time.perf_counter() - started
        ) * 1000

        records.append(
            {
                "endpoint": endpoint,
                "status": status,
                "successful": successful,
                "latency_ms": latency,
            }
        )

    return records


async def run_benchmark(
    workers,
    iterations,
    port=8766,
):
    if not 1 <= workers <= 200:
        raise ValueError(
            "Workers must be between 1 and 200."
        )

    if not 1 <= iterations <= 100:
        raise ValueError(
            "Iterations must be between 1 and 100."
        )

    limits = httpx.Limits(
        max_connections=workers,
        max_keepalive_connections=min(
            workers,
            50,
        ),
    )

    async with httpx.AsyncClient(
        base_url=f"http://127.0.0.1:{port}",
        timeout=30.0,
        limits=limits,
    ) as client:
        health = await client.get("/api/health")
        health.raise_for_status()

        if health.json().get("status") != "ready":
            raise RuntimeError(
                "TalentLens warehouse is not ready."
            )

        started = time.perf_counter()

        batches = await asyncio.gather(
            *[
                worker(
                    client,
                    index,
                    iterations,
                )
                for index in range(workers)
            ]
        )

        runtime = (
            time.perf_counter() - started
        )

    records = [
        row
        for batch in batches
        for row in batch
    ]

    valid = [
        row
        for row in records
        if row["successful"]
    ]

    endpoint_results = {}

    for _, endpoint, _ in WORKLOADS:
        rows = [
            row
            for row in records
            if row["endpoint"] == endpoint
        ]

        successful = [
            row
            for row in rows
            if row["successful"]
        ]

        endpoint_results[endpoint] = {
            "requests": len(rows),
            "successful": len(successful),
            "success_rate_pct": round(
                100 * len(successful)
                / max(len(rows), 1),
                4,
            ),
            **latency_summary(
                [
                    row["latency_ms"]
                    for row in successful
                ]
            ),
        }

    return {
        "platform": "TalentLens V2",
        "environment": (
            "Local synthetic demonstration"
        ),
        "concurrent_workers": workers,
        "requests_per_worker": iterations,
        "workload_count": len(WORKLOADS),
        "total_requests": len(records),
        "successful_requests": len(valid),
        "failed_requests": (
            len(records) - len(valid)
        ),
        "success_rate_pct": round(
            100 * len(valid) / len(records),
            4,
        ),
        "total_runtime_seconds": round(
            runtime,
            4,
        ),
        "requests_per_second": round(
            len(records) / runtime,
            4,
        ),
        "successful_requests_per_second": round(
            len(valid) / runtime,
            4,
        ),
        "status_counts": dict(
            Counter(
                row["status"]
                for row in records
            )
        ),
        "successful_request_latency": (
            latency_summary(
                [
                    row["latency_ms"]
                    for row in valid
                ]
            )
        ),
        "per_endpoint": endpoint_results,
    }


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--workers",
        type=int,
        default=25,
    )

    parser.add_argument(
        "--iterations",
        type=int,
        default=8,
    )

    parser.add_argument(
        "--port",
        type=int,
        default=8766,
    )

    args = parser.parse_args()

    report = asyncio.run(
        run_benchmark(
            args.workers,
            args.iterations,
            args.port,
        )
    )

    path = Path(
        "reports/talent_v2/"
        f"load_benchmark_{args.workers}.json"
    )

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print("\nTALENTLENS API LOAD BENCHMARK")
    print("=" * 55)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()