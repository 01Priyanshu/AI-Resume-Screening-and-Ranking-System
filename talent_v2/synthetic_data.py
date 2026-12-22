"""Generate reproducible synthetic recruitment profiles."""

import argparse
import hashlib
import json
import random
import time
from collections import Counter
from pathlib import Path

from talent_v2.taxonomy import (
    ADJACENT_ROLES,
    JOB_ROLES,
    SKILL_ALIASES,
)

SCENARIOS = (
    "strong_match",
    "partial_match",
    "keyword_only",
)

ROLE_INTROS = (
    "Professional project portfolio.",
    "Technical experience summary.",
    "Selected engineering projects.",
    "Applied technology experience.",
)

EVIDENCE_TEMPLATES = (
    "Implemented project workflows using {skill}.",
    "Applied {skill} in a technical project.",
    "Completed practical development tasks with {skill}.",
    "Used {skill} to investigate and resolve project issues.",
)


def generate_profiles(
    rows: int,
    seed: int = 42,
):
    """Generate annotated fictional candidate profiles."""

    if rows < 1:
        raise ValueError("Rows must be positive.")

    rng = random.Random(seed)

    roles = tuple(JOB_ROLES)

    for index in range(rows):
        target_role = roles[index % len(roles)]

        scenario = rng.choices(
            SCENARIOS,
            weights=(45, 35, 20),
            k=1,
        )[0]

        target_skills = list(
            JOB_ROLES[target_role]
        )

        if scenario == "strong_match":
            actual_role = target_role

            demonstrated = rng.sample(
                target_skills,
                rng.randint(
                    len(target_skills) - 1,
                    len(target_skills),
                ),
            )

            learning_goals = []
            relevance = 3

        elif scenario == "partial_match":
            actual_role = ADJACENT_ROLES[
                target_role
            ]

            adjacent_skills = list(
                JOB_ROLES[actual_role]
            )

            demonstrated = rng.sample(
                adjacent_skills,
                min(5, len(adjacent_skills)),
            )

            learning_goals = [
                skill
                for skill in target_skills
                if skill not in demonstrated
            ][:2]

            relevance = 1

        else:
            target_set = set(target_skills)

            unrelated_roles = sorted(
                (
                    role
                    for role in roles
                    if role != target_role
                ),
                key=lambda role: len(
                    target_set.intersection(
                        JOB_ROLES[role]
                    )
                ),
            )

            actual_role = rng.choice(
                unrelated_roles[:2]
            )

            unrelated_skills = list(
                JOB_ROLES[actual_role]
            )

            demonstrated = rng.sample(
                unrelated_skills,
                min(4, len(unrelated_skills)),
            )

            learning_goals = [
                skill
                for skill in target_skills
                if skill not in demonstrated
            ]

            relevance = 0

        evidence = []

        for skill in demonstrated:
            alias = rng.choice(
                SKILL_ALIASES[skill]
            )

            template = rng.choice(
                EVIDENCE_TEMPLATES
            )

            evidence.append(
                template.format(skill=alias)
            )

        rng.shuffle(evidence)

        sections = [
            f"Technical focus: {actual_role}",
            rng.choice(ROLE_INTROS),
            "PROJECT EXPERIENCE",
            *evidence,
        ]

        if learning_goals:
            aliases = [
                rng.choice(SKILL_ALIASES[skill])
                for skill in learning_goals
            ]

            sections.extend(
                [
                    "LEARNING GOALS",
                    "Interested in learning: "
                    + ", ".join(aliases)
                    + ".",
                ]
            )

        role_relevance = {
            target_role: relevance,
        }

        # The actual role may also be relevant to
        # a different job family.
        if actual_role != target_role:
            role_relevance[actual_role] = 2

        yield {
            "candidate_id": f"CAND-{index + 1:07d}",
            "dataset_type": "synthetic",
            "target_role": target_role,
            "actual_role": actual_role,
            "scenario": scenario,
            "relevance_grade": relevance,
            "role_relevance": role_relevance,
            "demonstrated_skills": sorted(
                demonstrated
            ),
            "learning_goals": sorted(
                learning_goals
            ),
            "text": "\n".join(sections),
        }


def write_dataset(
    rows: int,
    seed: int,
    output: Path,
):
    """Write JSONL data and calculate integrity metrics."""

    output.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    roles = Counter()
    scenarios = Counter()
    grades = Counter()
    digest = hashlib.sha256()

    started = time.perf_counter()

    with output.open("wb") as file:
        for profile in generate_profiles(rows, seed):
            line = (
                json.dumps(
                    profile,
                    ensure_ascii=False,
                )
                + "\n"
            ).encode("utf-8")

            file.write(line)
            digest.update(line)

            roles[profile["target_role"]] += 1
            scenarios[profile["scenario"]] += 1
            grades[profile["relevance_grade"]] += 1

    elapsed = time.perf_counter() - started

    return {
        "dataset_type": "Synthetic recruitment profiles",
        "total_profiles": rows,
        "seed": seed,
        "job_families": len(JOB_ROLES),
        "canonical_skills": len(SKILL_ALIASES),
        "role_distribution": dict(roles),
        "scenario_distribution": dict(scenarios),
        "relevance_distribution": dict(grades),
        "generation_seconds": round(elapsed, 4),
        "profiles_per_second": round(
            rows / max(elapsed, 0.000001),
            2,
        ),
        "file_size_mib": round(
            output.stat().st_size / (1024**2),
            2,
        ),
        "sha256": digest.hexdigest(),
        "personal_information": False,
        "intended_use": (
            "Controlled retrieval evaluation only. "
            "Not intended for real hiring decisions."
        ),
    }


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Generate TalentLens synthetic profiles"
        )
    )

    parser.add_argument(
        "--rows",
        type=int,
        default=100_000,
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=42,
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=Path(
            "data/talent_v2/profiles.jsonl"
        ),
    )

    args = parser.parse_args()

    report = write_dataset(
        args.rows,
        args.seed,
        args.output,
    )

    report_path = Path(
        "reports/talent_v2/"
        f"dataset_{args.rows}.json"
    )

    report_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    report_path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print("\nTALENTLENS V2 DATASET")
    print("=" * 55)
    print(json.dumps(report, indent=2))
    print(f"\nReport saved to: {report_path}")


if __name__ == "__main__":
    main()