"""TalentLens synthetic profile analytical warehouse."""

import argparse
import json
import time
from pathlib import Path

import duckdb

DEFAULT_WAREHOUSE = Path(
    "data/talent_v2/warehouse.duckdb"
)


def build_warehouse(
    input_path: Path,
    feature_path: Path,
    warehouse_path: Path,
):
    warehouse_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    if warehouse_path.exists():
        raise FileExistsError(
            "Warehouse already exists. "
            "Use a new output path."
        )

    started = time.perf_counter()

    with duckdb.connect(
        str(warehouse_path)
    ) as connection:
        connection.execute(
            """
            CREATE TEMP TABLE source_profiles AS
            SELECT
                candidate_id,
                target_role,
                actual_role,
                scenario,
                text
            FROM read_json_auto(
                ?,
                format = 'newline_delimited'
            )
            """,
            [str(input_path)],
        )

        connection.execute(
            """
            CREATE TEMP TABLE source_features AS
            SELECT
                candidate_id,
                mentioned_skills,
                demonstrated_skills
            FROM read_parquet(?)
            """,
            [str(feature_path)],
        )

        source_count, source_unique = (
            connection.execute(
                """
                SELECT
                    COUNT(*),
                    COUNT(DISTINCT candidate_id)
                FROM source_profiles
                """
            ).fetchone()
        )

        feature_count, feature_unique = (
            connection.execute(
                """
                SELECT
                    COUNT(*),
                    COUNT(DISTINCT candidate_id)
                FROM source_features
                """
            ).fetchone()
        )

        matched = connection.execute(
            """
            SELECT COUNT(*)
            FROM source_profiles p
            JOIN source_features f
            USING (candidate_id)
            """
        ).fetchone()[0]

        if not (
            source_count
            == source_unique
            == feature_count
            == feature_unique
            == matched
        ):
            raise ValueError(
                "Profile data failed "
                "identifier reconciliation."
            )

        connection.execute(
            """
            CREATE TABLE profiles AS
            SELECT
                p.candidate_id,
                p.target_role,
                p.actual_role,
                p.scenario,
                p.text,
                f.mentioned_skills,
                f.demonstrated_skills
            FROM source_profiles p
            JOIN source_features f
            USING (candidate_id)
            """
        )

        connection.execute(
            """
            CREATE UNIQUE INDEX profile_id_idx
            ON profiles(candidate_id)
            """
        )

        stats = connection.execute(
            """
            SELECT
                COUNT(*),
                COUNT(DISTINCT target_role),
                SUM(
                    list_count(demonstrated_skills)
                )
            FROM profiles
            """
        ).fetchone()

        connection.execute("CHECKPOINT")

    elapsed = time.perf_counter() - started

    return {
        "dataset_type": "Synthetic candidate corpus",
        "source_profiles": source_count,
        "feature_profiles": feature_count,
        "warehouse_profiles": stats[0],
        "job_families": stats[1],
        "skill_annotations": stats[2],
        "identifier_reconciliation": (
            source_count == matched
        ),
        "ingestion_seconds": round(elapsed, 4),
        "profiles_per_second": round(
            source_count / max(elapsed, 1e-12),
            2,
        ),
        "warehouse_size_mib": round(
            warehouse_path.stat().st_size
            / (1024**2),
            4,
        ),
    }


class TalentWarehouse:
    """Read-only analytical query interface."""

    def __init__(
        self,
        path: Path = DEFAULT_WAREHOUSE,
    ):
        self.path = Path(path)

    def query(
        self,
        sql: str,
        params: list | None = None,
    ):
        if not self.path.is_file():
            raise FileNotFoundError(
                "TalentLens warehouse is unavailable."
            )

        with duckdb.connect(
            str(self.path),
            read_only=True,
            config={"threads": "2"},
        ) as connection:
            result = connection.execute(
                sql,
                params or [],
            )

            columns = [
                column[0]
                for column in result.description
            ]

            return [
                dict(
                    zip(
                        columns,
                        row,
                        strict=True,
                    )
                )
                for row in result.fetchall()
            ]

    def overview(self):
        return self.query(
            """
            SELECT
                COUNT(*) AS total_profiles,
                COUNT(DISTINCT target_role)
                    AS job_families,
                SUM(
                    list_count(demonstrated_skills)
                ) AS skill_annotations,
                ROUND(
                    AVG(
                        list_count(
                            demonstrated_skills
                        )
                    ),
                    2
                ) AS average_skills
            FROM profiles
            """
        )[0]

    def roles(self):
        return self.query(
            """
            SELECT
                target_role AS role,
                COUNT(*) AS profiles
            FROM profiles
            GROUP BY target_role
            ORDER BY profiles DESC, role
            """
        )

    def scenarios(self):
        return self.query(
            """
            SELECT
                scenario,
                COUNT(*) AS profiles
            FROM profiles
            GROUP BY scenario
            ORDER BY profiles DESC
            """
        )

    def skills(self):
        return self.query(
            """
            SELECT
                skill,
                COUNT(*) AS profiles
            FROM profiles,
            UNNEST(demonstrated_skills) AS t(skill)
            GROUP BY skill
            ORDER BY profiles DESC, skill
            """
        )

    def profile(self, candidate_id: str):
        rows = self.query(
            """
            SELECT *
            FROM profiles
            WHERE candidate_id = ?
            """,
            [candidate_id],
        )

        return rows[0] if rows else None

    def search(
        self,
        required_skills: list[str],
        limit: int = 10,
    ):
        if not required_skills:
            return []

        if not 1 <= limit <= 50:
            raise ValueError(
                "Limit must be between 1 and 50."
            )

        required_skills = sorted(
            set(required_skills)
        )

        return self.query(
            """
            WITH matches AS (
                SELECT
                    candidate_id,
                    demonstrated_skills,
                    list_intersect(
                        demonstrated_skills,
                        ?::VARCHAR[]
                    ) AS matched_skills
                FROM profiles
            )
            SELECT
                candidate_id,
                demonstrated_skills,
                matched_skills,
                list_count(matched_skills)
                    AS match_count,
                ROUND(
                    list_count(matched_skills)
                    * 1.0 / ?,
                    4
                ) AS evidence_coverage
            FROM matches
            WHERE list_count(matched_skills) > 0
            ORDER BY
                match_count DESC,
                candidate_id
            LIMIT ?
            """,
            [
                required_skills,
                len(required_skills),
                limit,
            ],
        )


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_WAREHOUSE,
    )

    args = parser.parse_args()

    result = build_warehouse(
        Path("data/talent_v2/profiles.jsonl"),
        Path(
            "data/talent_v2/"
            "profile_features.parquet"
        ),
        args.output,
    )

    report = Path(
        "reports/talent_v2/"
        "warehouse_benchmark.json"
    )

    report.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    report.write_text(
        json.dumps(result, indent=2),
        encoding="utf-8",
    )

    print("\nTALENTLENS ANALYTICAL WAREHOUSE")
    print("=" * 55)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()