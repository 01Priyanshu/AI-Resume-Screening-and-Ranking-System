"""Two-stage retrieval for synthetic profile search."""

import numpy as np

from talent_v2.retrieval import RetrievalIndex


def two_stage_rank(
    index: RetrievalIndex,
    query: str,
    top_k: int = 10,
    pool_size: int = 1000,
):
    """Retrieve by evidence and rerank a bounded shortlist."""

    if not query.strip():
        raise ValueError(
            "Query cannot be empty."
        )

    if top_k < 1:
        raise ValueError(
            "top_k must be positive."
        )

    if pool_size < top_k:
        raise ValueError(
            "Pool size must be at least top_k."
        )

    evidence_scores = index.score(
        query,
        "evidence",
    )

    shortlist_size = min(
        pool_size,
        index.size,
    )

    shortlist = np.argsort(
        -evidence_scores,
        kind="stable",
    )[:shortlist_size]

    query_vector = (
        index.vectorizer.transform(
            [query]
        )
    )

    lexical_scores = (
        index.tfidf_matrix[shortlist]
        @ query_vector.T
    ).toarray().ravel()

    hybrid_scores = (
        0.8 * evidence_scores[shortlist]
        + 0.2 * lexical_scores
    )

    reranked = np.argsort(
        -hybrid_scores,
        kind="stable",
    )[:top_k]

    return [
        {
            "candidate_id": (
                index.candidate_ids[
                    shortlist[position]
                ]
            ),
            "score": round(
                float(
                    hybrid_scores[position]
                ),
                8,
            ),
        }
        for position in reranked
    ]