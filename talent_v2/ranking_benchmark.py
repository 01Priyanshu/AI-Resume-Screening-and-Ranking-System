"""Benchmark synthetic profile retrieval methods."""

import argparse
import json
import statistics
import time
from pathlib import Path

import pyarrow.parquet as pq

from talent_v2.ranking_metrics import evaluate_ranking
from talent_v2.retrieval import METHODS, RetrievalIndex
from talent_v2.taxonomy import JOB_ROLES

QUERY_VARIANTS = {
    "Data Analyst": (
        ("Python SQL Excel reporting and "
        "statistical analysis data validation"),
        ("Data visualization with Pandas, "
        "structured query language and Excel"),
    ),
    "BI Analyst": (
        "Power BI Tableau DAX reporting SQL",
        ("Business intelligence dashboards "
        "Excel PowerBI data warehouse"),
    ),
    "Data Scientist": (
        ("Python machine learning statistics "
        "scikit-learn forecasting"),
        ("Predictive forecasting with sklearn "
        "Pandas NumPy and SQL"),
    ),
    "Data Engineer": (
        "ETL Python Spark Airflow PostgreSQL",
        ("PySpark data pipelines, Postgres "
        "data warehouse and data validation"),
    ),
    "ML Engineer": (
        ("Machine learning PyTorch Docker "
        "FastAPI Kubernetes CI/CD"),
        ("Deploy ML modeling with containers "
        "K8s PyTorch and continuous integration"),
    ),
    "Backend Engineer": (
        "Python REST API PostgreSQL Docker Git",
        ("Java FastAPI RESTful services "
        "Postgres containerization"),
    ),
    "QA Engineer": (
        ("Python pytest Selenium automated testing "
        "SQL data quality"),
        ("Software testing data validation "
        "continuous integration Selenium"),
    ),
    "NLP Engineer": (
        ("Natural language processing transformers "
        "PyTorch text embeddings"),
        ("Information retrieval, semantic embeddings "
        "transformer models Python"),
    ),
}


def load_profiles(
    input_path: Path,
    features_path: Path,
):
    profiles = []

    with input_path.open(
        encoding="utf-8"
    ) as source:
        for line in source:
            if line.strip():
                profiles.append(
                    json.loads(line)
                )

    feature_rows = pq.read_table(
        features_path
    ).to_pylist()

    features = {
        row["candidate_id"]: row
        for row in feature_rows
    }

    candidate_ids = [
        row["candidate_id"]
        for row in profiles
    ]

    if (
        len(features) != len(feature_rows)
        or len(set(candidate_ids)) != len(profiles)
    ):
        raise ValueError(
            "Duplicate candidate identifiers detected."
        )

    if set(candidate_ids) != set(features):
        raise ValueError(
            "Dataset and feature identifiers differ."
        )

    texts = [
        row["text"]
        for row in profiles
    ]

    mentioned = [
        features[candidate_id]["mentioned_skills"]
        for candidate_id in candidate_ids
    ]

    demonstrated = [
        features[candidate_id]["demonstrated_skills"]
        for candidate_id in candidate_ids
    ]

    return (
        profiles,
        candidate_ids,
        texts,
        mentioned,
        demonstrated,
    )


def build_queries():
    queries = []

    for role, skills in JOB_ROLES.items():
        queries.append(
            {
                "role": role,
                "query": (
                    f"{role}: "
                    + ", ".join(skills)
                ),
            }
        )

        for variant in QUERY_VARIANTS[role]:
            queries.append(
                {
                    "role": role,
                    "query": variant,
                }
            )

    return queries


def run_benchmark(
    input_path: Path,
    features_path: Path,
    repeats: int = 3,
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

    started = time.perf_counter()

    print(
        f"Indexing {len(profiles):,} profiles...",
        flush=True,
    )

    index = RetrievalIndex(
        candidate_ids,
        texts,
        mentioned,
        demonstrated,
    )

    index_seconds = (
        time.perf_counter() - started
    )

    queries = build_queries()

    relevance_by_role = {
        role: {
            profile["candidate_id"]: (
                profile["role_relevance"].get(
                    role,
                    0,
                )
            )
            for profile in profiles
        }
        for role in JOB_ROLES
    }

    results = {}

    for method in METHODS:
        query_results = []
        timings = []

        print(
            f"\nEvaluating {method.upper()}...",
            flush=True,
        )

        # Warm up the selected retrieval method.
        index.rank(
            queries[0]["query"],
            method=method,
            top_k=100,
        )

        for query_case in queries:
            query = query_case["query"]
            role = query_case["role"]

            latencies = []

            for _ in range(repeats):
                query_started = (
                    time.perf_counter()
                )

                ranking = index.rank(
                    query,
                    method,
                    top_k=100,
                )

                latencies.append(
                    (
                        time.perf_counter()
                        - query_started
                    ) * 1000
                )

            ids = [
                row["candidate_id"]
                for row in ranking
            ]

            relevance = relevance_by_role[
                role
            ]

            metrics = evaluate_ranking(
                ids,
                relevance,
                k=10,
            )

            extended_metrics = evaluate_ranking(
                ids,
                relevance,
                k=100,
            )

            median_ms = statistics.median(
                latencies
            )

            timings.extend(latencies)

            query_results.append(
                {
                    "role": role,
                    "query": query,
                    **metrics,
                    "recall_at_100": (
                        extended_metrics[
                            "recall_at_100"
                        ]
                    ),
                    "median_latency_ms": (
                        round(median_ms, 4)
                    ),
                }
            )

        summary = {
            metric: round(
                statistics.mean(
                    row[metric]
                    for row in query_results
                ),
                6,
            )
            for metric in (
                "precision_at_10",
                "recall_at_10",
                "ndcg_at_10",
                "mrr_at_10",
                "recall_at_100",
            )
        }

        summary["median_latency_ms"] = round(
            statistics.median(timings),
            4,
        )

        results[method] = {
            "summary": summary,
            "queries": query_results,
        }

        print(
            json.dumps(
                summary,
                indent=2,
            )
        )

    bm25_ndcg = results[
        "bm25"
    ]["summary"]["ndcg_at_10"]

    hybrid_ndcg = results[
        "hybrid"
    ]["summary"]["ndcg_at_10"]

    improvement = (
        (hybrid_ndcg - bm25_ndcg)
        / bm25_ndcg
        * 100
        if bm25_ndcg > 0
        else None
    )

    return {
        "dataset_type": (
            "Synthetic candidate retrieval benchmark"
        ),
        "profiles_indexed": len(profiles),
        "queries": len(queries),
        "job_families": len(JOB_ROLES),
        "retrieval_methods": len(METHODS),
        "repeats_per_query": repeats,
        "index_build_seconds": round(
            index_seconds,
            4,
        ),
        "index_profiles_per_second": round(
            len(profiles)
            / max(index_seconds, 1e-12),
            2,
        ),
        "lsa_components": (
            index.semantic_matrix.shape[1]
        ),
        "hybrid_ndcg_improvement_vs_bm25_pct": (
            round(improvement, 4)
            if improvement is not None
            else None
        ),
        "results": results,
        "evaluation_scope": (
            "Synthetic scenario labels and role-based "
            "queries. No real hiring validation."
        ),
    }


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--input",
        type=Path,
        default=Path(
            "data/talent_v2/profiles.jsonl"
        ),
    )

    parser.add_argument(
        "--features",
        type=Path,
        default=Path(
            "data/talent_v2/"
            "profile_features.parquet"
        ),
    )

    parser.add_argument(
        "--repeats",
        type=int,
        default=3,
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=Path(
            "reports/talent_v2/"
            "ranking_benchmark.json"
        ),
    )

    args = parser.parse_args()

    report = run_benchmark(
        args.input,
        args.features,
        args.repeats,
    )

    args.output.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    args.output.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print("\nRANKING BENCHMARK COMPLETE")
    print("=" * 60)

    for method, result in report["results"].items():
        summary = result["summary"]

        print(
            f"{method:10} "
            f"NDCG@10: "
            f"{summary['ndcg_at_10']:.4f} "
            f"Precision@10: "
            f"{summary['precision_at_10']:.4f} "
            f"Latency: "
            f"{summary['median_latency_ms']:.2f} ms"
        )

    print(f"\nReport saved to: {args.output}")


if __name__ == "__main__":
    main()