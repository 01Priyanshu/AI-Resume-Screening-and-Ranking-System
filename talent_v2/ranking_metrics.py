"""Standard information retrieval evaluation metrics."""

import math


def dcg(grades: list[int]) -> float:
    """Discounted cumulative gain."""

    return sum(
        (2**grade - 1)
        / math.log2(position + 2)
        for position, grade in enumerate(grades)
    )


def evaluate_ranking(
    retrieved_ids: list[str],
    relevance: dict[str, int],
    k: int = 10,
):
    """Evaluate ranked synthetic document retrieval."""

    if k < 1:
        raise ValueError(
            "k must be positive."
        )

    selected = retrieved_ids[:k]

    if len(selected) != len(set(selected)):
        raise ValueError(
            "Retrieved identifiers must be unique."
        )

    grades = [
        relevance.get(candidate_id, 0)
        for candidate_id in selected
    ]

    relevant_count = sum(
        grade >= 2
        for grade in relevance.values()
    )

    hits = sum(
        grade >= 2
        for grade in grades
    )

    precision = hits / max(len(selected), 1)

    recall = hits / max(
        relevant_count,
        1,
    )

    ideal_grades = sorted(
        relevance.values(),
        reverse=True,
    )[:k]

    ideal_dcg = dcg(ideal_grades)

    ndcg = (
        dcg(grades) / ideal_dcg
        if ideal_dcg > 0
        else 0.0
    )

    reciprocal_rank = 0.0

    for position, grade in enumerate(
        grades,
        start=1,
    ):
        if grade >= 2:
            reciprocal_rank = 1 / position
            break

    return {
        f"precision_at_{k}": precision,
        f"recall_at_{k}": recall,
        f"ndcg_at_{k}": ndcg,
        f"mrr_at_{k}": reciprocal_rank,
        f"relevant_hits_at_{k}": hits,
    }