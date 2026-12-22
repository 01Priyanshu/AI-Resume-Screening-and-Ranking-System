"""Benchmark evidence-aware skill extraction."""

import argparse
import json
import time
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from talent_v2.skill_extractor import extract_skills

FEATURE_SCHEMA = pa.schema(
    [
        ("candidate_id", pa.string()),
        ("mentioned_skills", pa.list_(pa.string())),
        ("demonstrated_skills", pa.list_(pa.string())),
    ]
)


def update_counts(
    counts: dict,
    predicted: set[str],
    expected: set[str],
):
    counts["true_positives"] += len(
        predicted & expected
    )

    counts["false_positives"] += len(
        predicted - expected
    )

    counts["false_negatives"] += len(
        expected - predicted
    )


def calculate_metrics(counts: dict) -> dict:
    """Calculate micro-averaged extraction metrics."""

    tp = counts["true_positives"]
    fp = counts["false_positives"]
    fn = counts["false_negatives"]

    precision = tp / max(tp + fp, 1)
    recall = tp / max(tp + fn, 1)

    f1 = (
        2 * precision * recall
        / max(precision + recall, 1e-12)
    )

    return {
        **counts,
        "precision": round(precision, 6),
        "recall": round(recall, 6),
        "f1": round(f1, 6),
    }


def benchmark(
    input_path: Path,
    output_path: Path,
):
    """Evaluate extraction against synthetic annotations."""

    baseline = {
        "true_positives": 0,
        "false_positives": 0,
        "false_negatives": 0,
    }

    contextual = baseline.copy()

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    batch = []
    total = 0

    exact_baseline = 0
    exact_contextual = 0

    started = time.perf_counter()

    with (
        input_path.open(
            encoding="utf-8"
        ) as source,
        pq.ParquetWriter(
            output_path,
            FEATURE_SCHEMA,
            compression="zstd",
        ) as writer,
    ):
        for line in source:
            if not line.strip():
                continue

            profile = json.loads(line)

            expected = set(
                profile["demonstrated_skills"]
            )

            extracted = extract_skills(
                profile["text"]
            )

            all_mentions = set(
                extracted["mentioned_skills"]
            )

            demonstrated = set(
                extracted["demonstrated_skills"]
            )

            update_counts(
                baseline,
                all_mentions,
                expected,
            )

            update_counts(
                contextual,
                demonstrated,
                expected,
            )

            exact_baseline += int(
                all_mentions == expected
            )

            exact_contextual += int(
                demonstrated == expected
            )

            batch.append(
                {
                    "candidate_id": (
                        profile["candidate_id"]
                    ),
                    "mentioned_skills": sorted(
                        all_mentions
                    ),
                    "demonstrated_skills": sorted(
                        demonstrated
                    ),
                }
            )

            total += 1

            if len(batch) >= 5000:
                writer.write_table(
                    pa.Table.from_pylist(
                        batch,
                        schema=FEATURE_SCHEMA,
                    )
                )

                batch.clear()

            if total % 10_000 == 0:
                print(
                    f"Processed {total:,} profiles...",
                    flush=True,
                )

        if batch:
            writer.write_table(
                pa.Table.from_pylist(
                    batch,
                    schema=FEATURE_SCHEMA,
                )
            )

    if total == 0:
        raise ValueError("Input dataset is empty.")

    elapsed = time.perf_counter() - started

    baseline_result = calculate_metrics(
        baseline
    )

    contextual_result = calculate_metrics(
        contextual
    )

    false_positive_reduction = (
        (
            baseline["false_positives"]
            - contextual["false_positives"]
        )
        / max(
            baseline["false_positives"],
            1,
        )
        * 100
    )

    f1_improvement = (
        (
            contextual_result["f1"]
            - baseline_result["f1"]
        )
        / max(
            baseline_result["f1"],
            1e-12,
        )
        * 100
    )

    return {
        "dataset_type": (
            "Synthetic annotated candidate profiles"
        ),
        "profiles_processed": total,
        "execution_seconds": round(elapsed, 4),
        "profiles_per_second": round(
            total / max(elapsed, 1e-12),
            2,
        ),
        "keyword_baseline": {
            **baseline_result,
            "exact_match_rate": round(
                exact_baseline / total,
                6,
            ),
        },
        "evidence_aware_extraction": {
            **contextual_result,
            "exact_match_rate": round(
                exact_contextual / total,
                6,
            ),
        },
        "false_positive_reduction_pct": round(
            false_positive_reduction,
            4,
        ),
        "f1_relative_improvement_pct": round(
            f1_improvement,
            4,
        ),
        "input_size_mib": round(
            input_path.stat().st_size
            / (1024**2),
            4,
        ),
        "feature_file_size_mib": round(
            output_path.stat().st_size
            / (1024**2),
            4,
        ),
        "evaluation_scope": (
            "Controlled template-generated corpus. "
            "Not independently annotated resumes."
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
        "--output",
        type=Path,
        default=Path(
            "data/talent_v2/profile_features.parquet"
        ),
    )

    parser.add_argument(
        "--report",
        type=Path,
        default=Path(
            "reports/talent_v2/"
            "extraction_benchmark.json"
        ),
    )

    args = parser.parse_args()

    result = benchmark(
        args.input,
        args.output,
    )

    args.report.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    args.report.write_text(
        json.dumps(result, indent=2),
        encoding="utf-8",
    )

    print("\nSKILL EXTRACTION BENCHMARK")
    print("=" * 55)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()