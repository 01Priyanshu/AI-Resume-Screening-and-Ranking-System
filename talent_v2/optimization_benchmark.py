"""Evaluate two-stage retrieval speed and ranking quality."""

import argparse
import json
import statistics
import time
from pathlib import Path

from talent_v2.optimized_retrieval import two_stage_rank
from talent_v2.ranking_benchmark import (
    build_queries,
    load_profiles,
)
from talent_v2.ranking_metrics import evaluate_ranking
from talent_v2.retrieval import RetrievalIndex


def run_benchmark(
    input_path: Path,
    features_path: Path,
    repeats: int = 5,
):
    if repeats < 1:
        raise ValueError(
            "Repeats must be positive."
        )

    (
        profiles,
        candidate_ids,
        texts,
        mentioned,
        demonstrated,
    ) = load_profiles(
        input_path,
        features_path,
    )

    index = RetrievalIndex(
        candidate_ids,
        texts,
        mentioned,
        demonstrated,
    )

    queries = build_queries()

    relevance = {}

    for case in queries:
        role = case["role"]

        if role not in relevance:
            relevance[role] = {
                profile["candidate_id"]: (
                    profile["role_relevance"].get(
                        role,
                        0,
                    )
                )
                for profile in profiles
            }

    configurations = {
        "full_hybrid": None,
        "two_stage_100": 100,
        "two_stage_500": 500,
        "two_stage_1000": 1000,
        "two_stage_2000": 2000,
    }

    results = {}

    baseline_rankings = {}

    for method, pool_size in configurations.items():
        timings = []
        ndcg_values = []
        precision_values = []
        overlap_values = []

        def retrieve(query, pool_size=pool_size):
            if pool_size is None:
                return index.rank(
                    query,
                    "hybrid",
                    top_k=10,
                )

            return two_stage_rank(
                index,
                query,
                top_k=10,
                pool_size=pool_size,
            )

        retrieve(queries[0]["query"])

        for position, case in enumerate(queries):
            query = case["query"]

            for _ in range(repeats):
                started = (
                    time.perf_counter()
                )

                ranking = retrieve(query)

                timings.append(
                    (
                        time.perf_counter()
                        - started
                    ) * 1000
                )

            ids = [
                row["candidate_id"]
                for row in ranking
            ]

            metrics = evaluate_ranking(
                ids,
                relevance[case["role"]],
                k=10,
            )

            ndcg_values.append(
                metrics["ndcg_at_10"]
            )

            precision_values.append(
                metrics["precision_at_10"]
            )

            if pool_size is None:
                baseline_rankings[position] = (
                    set(ids)
                )

            overlap_values.append(
                len(
                    set(ids)
                    & baseline_rankings[position]
                )
                / max(len(ids), 1)
            )

        results[method] = {
            "pool_size": pool_size,
            "ndcg_at_10": round(
                statistics.mean(ndcg_values),
                6,
            ),
            "precision_at_10": round(
                statistics.mean(
                    precision_values
                ),
                6,
            ),
            "baseline_result_overlap": round(
                statistics.mean(overlap_values),
                6,
            ),
            "median_latency_ms": round(
                statistics.median(timings),
                4,
            ),
        }

    baseline = results["full_hybrid"]

    for result in results.values():
        latency = result["median_latency_ms"]

        result["speedup"] = round(
            baseline["median_latency_ms"]
            / max(latency, 1e-12),
            4,
        )

        result["ndcg_difference"] = round(
            result["ndcg_at_10"]
            - baseline["ndcg_at_10"],
            6,
        )

    return {
        "dataset_type": "Synthetic retrieval corpus",
        "profiles": len(profiles),
        "queries": len(queries),
        "repeats": repeats,
        "results": results,
    }


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--repeats",
        type=int,
        default=5,
    )

    args = parser.parse_args()

    result = run_benchmark(
        Path("data/talent_v2/profiles.jsonl"),
        Path(
            "data/talent_v2/profile_features.parquet"
        ),
        args.repeats,
    )

    report = Path(
        "reports/talent_v2/"
        "optimization_benchmark.json"
    )

    report.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    report.write_text(
        json.dumps(result, indent=2),
        encoding="utf-8",
    )

    print("\nTWO-STAGE RETRIEVAL BENCHMARK")
    print("=" * 55)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
