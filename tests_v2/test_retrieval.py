import numpy as np
import pytest

from talent_v2.ranking_metrics import (
    dcg,
    evaluate_ranking,
)
from talent_v2.retrieval import (
    METHODS,
    RetrievalIndex,
    tokenize,
)


@pytest.fixture(scope="module")
def retrieval_index():
    return RetrievalIndex(
        candidate_ids=["A", "B", "C", "D"],
        texts=[
            "Implemented Python and SQL projects",
            "Interested in learning Python and SQL",
            "Implemented Docker and FastAPI services",
            "Applied Python analytics with Pandas",
        ],
        mentioned_skills=[
            ["Python", "SQL"],
            ["Python", "SQL"],
            ["Docker", "FastAPI"],
            ["Python", "Pandas"],
        ],
        demonstrated_skills=[
            ["Python", "SQL"],
            [],
            ["Docker", "FastAPI"],
            ["Python", "Pandas"],
        ],
    )


def test_tokenizer():
    assert tokenize(
        "Python, SQL!"
    ) == ["python", "sql"]


@pytest.mark.parametrize("method", METHODS)
def test_retrieval_methods(
    retrieval_index,
    method,
):
    result = retrieval_index.rank(
        "Python SQL",
        method,
        top_k=3,
    )

    assert len(result) == 3

    identifiers = [
        row["candidate_id"]
        for row in result
    ]

    assert len(set(identifiers)) == 3


def test_evidence_matching(retrieval_index):
    result = retrieval_index.rank(
        "Python SQL",
        "evidence",
    )

    assert result[0]["candidate_id"] == "A"


def test_hybrid_matching(retrieval_index):
    result = retrieval_index.rank(
        "Python SQL",
        "hybrid",
    )

    assert result[0]["candidate_id"] == "A"


def test_keyword_only_candidate(
    retrieval_index,
):
    lexical = retrieval_index.score(
        "Python SQL",
        "keyword",
    )

    evidence = retrieval_index.score(
        "Python SQL",
        "evidence",
    )

    assert lexical[1] == 1
    assert evidence[1] == 0


def test_score_dimensions(retrieval_index):
    scores = retrieval_index.score(
        "Python",
        "hybrid",
    )

    assert scores.shape == (4,)
    assert np.isfinite(scores).all()


def test_deterministic_ranking(
    retrieval_index,
):
    first = retrieval_index.rank(
        "Python SQL"
    )

    second = retrieval_index.rank(
        "Python SQL"
    )

    assert first == second


def test_invalid_method(retrieval_index):
    with pytest.raises(ValueError):
        retrieval_index.rank(
            "Python",
            "invalid",
        )


def test_empty_query(retrieval_index):
    with pytest.raises(ValueError):
        retrieval_index.rank("")


def test_invalid_top_k(retrieval_index):
    with pytest.raises(ValueError):
        retrieval_index.rank(
            "Python",
            top_k=0,
        )


def test_perfect_ranking():
    metrics = evaluate_ranking(
        ["A", "B", "C"],
        {"A": 3, "B": 2, "C": 0},
        k=2,
    )

    assert metrics["precision_at_2"] == 1
    assert metrics["recall_at_2"] == 1
    assert metrics["ndcg_at_2"] == 1
    assert metrics["mrr_at_2"] == 1


def test_imperfect_ranking():
    metrics = evaluate_ranking(
        ["C", "A", "B"],
        {"A": 3, "B": 2, "C": 0},
        k=2,
    )

    assert metrics["precision_at_2"] == 0.5
    assert metrics["recall_at_2"] == 0.5
    assert metrics["mrr_at_2"] == 0.5
    assert metrics["ndcg_at_2"] < 1


def test_zero_relevance():
    metrics = evaluate_ranking(
        ["A", "B"],
        {},
        k=2,
    )

    assert metrics["ndcg_at_2"] == 0
    assert metrics["mrr_at_2"] == 0


def test_duplicate_retrieval():
    with pytest.raises(ValueError):
        evaluate_ranking(
            ["A", "A"],
            {"A": 3},
        )


def test_dcg_prefers_best_order():
    assert dcg([3, 2, 0]) > dcg([0, 2, 3])


def test_invalid_index_lengths():
    with pytest.raises(ValueError):
        RetrievalIndex(
            ["A", "B"],
            ["Python"],
            [["Python"]],
            [["Python"]],
        )