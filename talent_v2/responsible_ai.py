"""Controlled robustness and counterfactual evaluations."""

import json
from pathlib import Path

from talent_v2.extraction_benchmark import (
    calculate_metrics,
    update_counts,
)
from talent_v2.retrieval import RetrievalIndex
from talent_v2.skill_extractor import extract_skills
from talent_v2.synthetic_data import generate_profiles
from talent_v2.taxonomy import JOB_ROLES

# Independently authored challenge examples.
# These are intentionally different from the generator.
CHALLENGE_CASES = [
    {
        "case": "standard_experience",
        "text": (
            "PROJECT EXPERIENCE\n"
            "Built services using Python and FastAPI."
        ),
        "expected": ["Python", "FastAPI"],
    },
    {
        "case": "alias_normalization",
        "text": (
            "WORK EXPERIENCE\n"
            "Built PowerBI reports with Postgres."
        ),
        "expected": ["Power BI", "PostgreSQL"],
    },
    {
        "case": "learning_goal",
        "text": (
            "PROJECT EXPERIENCE\n"
            "Implemented Python analytics.\n"
            "LEARNING GOALS\n"
            "Interested in learning PyTorch."
        ),
        "expected": ["Python"],
    },
    {
        "case": "negative_statement",
        "text": (
            "WORK EXPERIENCE\n"
            "No experience with Kubernetes."
        ),
        "expected": [],
    },
    {
        "case": "mixed_positive_negative",
        "text": (
            "WORK EXPERIENCE\n"
            "No experience with Docker, but "
            "implemented REST APIs using Python."
        ),
        "expected": ["Python"],
    },
    {
        "case": "coursework_only",
        "text": (
            "EDUCATION\n"
            "Completed a lecture about TensorFlow."
        ),
        "expected": [],
    },
    {
        "case": "unsupported_heading",
        "text": (
            "EMPLOYMENT HISTORY AND ACHIEVEMENTS\n"
            "Built automated workflows with SQL."
        ),
        "expected": ["SQL"],
    },
    {
        "case": "keyword_boundary",
        "text": (
            "PROJECT EXPERIENCE\n"
            "Developed JavaScript visualizations."
        ),
        "expected": ["JavaScript"],
    },
    {
        "case": "self_reported_skills",
        "text": (
            "TECHNICAL SKILLS\n"
            "Python, SQL, Docker."
        ),
        "expected": [],
    },
    {
        "case": "mixed_sections",
        "text": (
            "TECHNICAL SKILLS\n"
            "Docker and Kubernetes.\n"
            "WORK EXPERIENCE\n"
            "Developed Python services."
        ),
        "expected": ["Python"],
    },
    {
        "case": "observational_exposure",
        "text": (
            "WORK EXPERIENCE\n"
            "Observed a colleague using PyTorch."
        ),
        "expected": [],
    },
    {
        "case": "negation_variant",
        "text": (
            "WORK EXPERIENCE\n"
            "I did not use Spark."
        ),
        "expected": [],
    },
    {
        "case": "multiple_evidence_lines",
        "text": (
            "PROJECTS\n"
            "Applied Pandas for analytics.\n"
            "Built Tableau visual reports."
        ),
        "expected": ["Pandas", "Tableau"],
    },
    {
        "case": "nontechnical_document",
        "text": (
            "PROFILE\n"
            "Team collaboration and organization."
        ),
        "expected": [],
    },
    {
        "case": "abbreviated_skill",
        "text": (
            "WORK EXPERIENCE\n"
            "Operated K8s clusters."
        ),
        "expected": ["Kubernetes"],
    },
    {
        "case": "future_intention",
        "text": (
            "WORK EXPERIENCE\n"
            "I hope to use Apache Airflow someday."
        ),
        "expected": [],
    },
]


def challenge_evaluation():
    """Measure extraction on authored stress cases."""

    keyword_counts = {
        "true_positives": 0,
        "false_positives": 0,
        "false_negatives": 0,
    }

    evidence_counts = keyword_counts.copy()

    results = []

    for case in CHALLENGE_CASES:
        expected = set(case["expected"])

        extracted = extract_skills(
            case["text"]
        )

        keywords = set(
            extracted["mentioned_skills"]
        )

        evidence = set(
            extracted["demonstrated_skills"]
        )

        update_counts(
            keyword_counts,
            keywords,
            expected,
        )

        update_counts(
            evidence_counts,
            evidence,
            expected,
        )

        results.append(
            {
                "case": case["case"],
                "expected": sorted(expected),
                "keyword_prediction": sorted(
                    keywords
                ),
                "evidence_prediction": sorted(
                    evidence
                ),
                "exact_match": evidence == expected,
                "false_positive_skills": sorted(
                    evidence - expected
                ),
                "missed_skills": sorted(
                    expected - evidence
                ),
            }
        )

    return {
        "total_cases": len(results),
        "exact_matches": sum(
            row["exact_match"]
            for row in results
        ),
        "keyword_baseline": calculate_metrics(
            keyword_counts
        ),
        "evidence_extraction": calculate_metrics(
            evidence_counts
        ),
        "cases": results,
    }


def counterfactual_evaluation(
    pairs: int = 200,
):
    """Test score sensitivity to irrelevant identity text."""

    if pairs < 1:
        raise ValueError(
            "Pairs must be positive."
        )

    profiles = list(
        generate_profiles(
            pairs,
            seed=731,
        )
    )

    ids = []
    texts = []
    mentioned = []
    demonstrated = []

    consistent_extraction = 0

    for profile in profiles:
        base_text = profile["text"]

        variants = (
            ("Synthetic name: Alex Morgan\n"
            "Pronouns: he/him\n"),
            ("Synthetic name: Taylor Jordan\n"
            "Pronouns: she/her\n"),
        )

        evidence_sets = []

        for variant_index, prefix in enumerate(
            variants
        ):
            text = prefix + base_text

            extraction = extract_skills(text)

            ids.append(
                f"{profile['candidate_id']}-"
                f"{variant_index}"
            )

            texts.append(text)

            mentioned.append(
                extraction["mentioned_skills"]
            )

            demonstrated.append(
                extraction["demonstrated_skills"]
            )

            evidence_sets.append(
                extraction["demonstrated_skills"]
            )

        consistent_extraction += int(
            evidence_sets[0]
            == evidence_sets[1]
        )

    index = RetrievalIndex(
        ids,
        texts,
        mentioned,
        demonstrated,
    )

    methods = (
        "keyword",
        "tfidf",
        "bm25",
        "lsa",
        "evidence",
        "hybrid",
    )

    results = {}

    for method in methods:
        score_cache = {}

        differences = []

        for position, profile in enumerate(profiles):
            role = profile["target_role"]

            if role not in score_cache:
                query = ", ".join(
                    JOB_ROLES[role]
                )

                score_cache[role] = index.score(
                    query,
                    method,
                )

            scores = score_cache[role]

            difference = abs(
                float(scores[2 * position])
                - float(
                    scores[2 * position + 1]
                )
            )

            differences.append(difference)

        invariant = sum(
            difference <= 1e-8
            for difference in differences
        )

        results[method] = {
            "pairs": pairs,
            "unchanged_scores": invariant,
            "score_invariance_rate": round(
                invariant / pairs,
                6,
            ),
            "maximum_absolute_score_difference": (
                round(max(differences), 8)
            ),
        }

    return {
        "paired_synthetic_profiles": pairs,
        "profile_variants": pairs * 2,
        "extraction_invariance_rate": round(
            consistent_extraction / pairs,
            6,
        ),
        "retrieval_score_invariance": results,
        "limitation": (
            "A joint fictional-name and pronoun "
            "perturbation test. Does not establish "
            "fairness across real demographic groups "
            "or measure real hiring outcomes."
        ),
    }


def main():
    report = {
        "challenge_evaluation": (
            challenge_evaluation()
        ),
        "counterfactual_evaluation": (
            counterfactual_evaluation()
        ),
    }

    path = Path(
        "reports/talent_v2/"
        "responsible_ai_evaluation.json"
    )

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print("\nRESPONSIBLE AI EVALUATION")
    print("=" * 55)

    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()